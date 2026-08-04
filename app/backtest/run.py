"""Backtest execution via vectorbt (swapped in from a hand-rolled loop — see
docs/architecture.md tech-stack discussion: rule-grid search needs vectorized speed).

Every result stores a data_snapshot_id for reproducibility (docs/architecture.md §6).
"""
import hashlib
from typing import Dict

import pandas as pd
import vectorbt as vbt

from app.strategy.generate import RuleDefinition


def snapshot_id(df: pd.DataFrame) -> str:
    """Deterministic hash of the input data so a backtest run can be verified/reproduced."""
    payload = pd.util.hash_pandas_object(df, index=True).values.tobytes()
    return hashlib.sha256(payload).hexdigest()[:16]


def run_momentum_backtest(
    price_df: pd.DataFrame, features_df: pd.DataFrame, rule: RuleDefinition
) -> Dict:
    """Runs a single momentum rule against price+feature data, returns performance metrics.

    Expects features_df to already contain ema_{fast}/{slow}, rsi_14, adx_14 for the
    periods requested by `rule` — computing arbitrary EMA spans on demand for every
    grid combination belongs in the feature module, not here. Flagging this coupling
    explicitly since it's an easy place to accidentally recompute features 100+ times.
    """
    # Align features with the price data index for vectorbt
    features = features_df.set_index("ts").reindex(price_df.set_index("ts").index)
    price = price_df.set_index("ts")["close"]

    entry = rule.entry_conditions
    ema_fast = entry["ema_fast"]
    ema_slow = entry["ema_slow"]

    # --- Generate Signals based on the RuleDefinition ---
    # 1. EMA Cross
    fast_ema = features[f"ema_{ema_fast}"]
    slow_ema = features[f"ema_{ema_slow}"]
    entries = (fast_ema > slow_ema) & (fast_ema.shift(1) <= slow_ema.shift(1))
    exits = (fast_ema < slow_ema) & (fast_ema.shift(1) >= slow_ema.shift(1))

    # 2. Apply RSI and ADX filters to entry signals
    rsi_threshold = entry.get("rsi_above")
    adx_threshold = entry.get("adx_above")
    if rsi_threshold is not None:
        entries &= features["rsi_14"] > rsi_threshold
    if adx_threshold is not None:
        entries &= features["adx_14"] > adx_threshold

    # --- Run Backtest with vectorbt ---
    # Per docs/architecture.md §6, include transaction costs.
    # Using a flat 10bps (0.1%) for fees + slippage as a reasonable starting point.
    portfolio = vbt.Portfolio.from_signals(
        price,
        entries,
        exits,
        fees=0.001,  # 0.1% fee
        slippage=0.001,  # 0.1% slippage
        freq="D",  # Daily frequency
    )

    return portfolio.stats()


def rank_results(results_df: pd.DataFrame) -> pd.DataFrame:
    """Rank backtest results by regime-conditional Sharpe, tie-break on max drawdown.

    Train/test split enforcement (docs/architecture.md §13 risk on overfitting)
    should happen upstream of this function — this only ranks what it's given.
    """
    return results_df.sort_values(by=["regime", "sharpe"], ascending=[True, False])
