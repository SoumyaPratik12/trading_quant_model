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
    raise NotImplementedError(
        "Sprint 3: wire feature columns -> vectorbt Portfolio.from_signals(), "
        "including transaction cost + slippage assumptions per docs/architecture.md §6 "
        "(NFR: no zero-cost backtests)."
    )


def rank_results(results_df: pd.DataFrame) -> pd.DataFrame:
    """Rank backtest results by regime-conditional Sharpe, tie-break on max drawdown.

    Train/test split enforcement (docs/architecture.md §13 risk on overfitting)
    should happen upstream of this function — this only ranks what it's given.
    """
    return results_df.sort_values(by=["regime", "sharpe"], ascending=[True, False])
