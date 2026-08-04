"""Bounded rule-grid strategy generator (GA deferred to Phase 2 — see docs/architecture.md §5).

Generates entry/exit rule combinations from small parameter grids rather than
free-form evolution, so every strategy in the leaderboard is auditable.
"""
from dataclasses import dataclass, field
from itertools import product
from typing import List


@dataclass
class RuleDefinition:
    strategy_type: str  # momentum | mean_reversion | breakout
    entry_conditions: dict = field(default_factory=dict)
    exit_conditions: dict = field(default_factory=dict)


def generate_momentum_grid() -> List[RuleDefinition]:
    """EMA-cross + RSI + ADX filter grid.

    Grid size here: 3 EMA-fast x 3 EMA-slow x 4 RSI thresholds x 3 ADX thresholds
    = 108 combinations (after dropping fast>=slow pairs). Keep grids this small
    deliberately — the point of the MVP is an auditable leaderboard, not a search
    over thousands of untested combinations.
    """
    ema_fast_options = [10, 20, 30]
    ema_slow_options = [50, 100, 150]
    rsi_thresholds = [55, 60, 65, 70]
    adx_thresholds = [20, 25, 30]

    rules = []
    for fast, slow, rsi_th, adx_th in product(
        ema_fast_options, ema_slow_options, rsi_thresholds, adx_thresholds
    ):
        if fast >= slow:
            continue
        rules.append(
            RuleDefinition(
                strategy_type="momentum",
                entry_conditions={
                    "ema_fast": fast,
                    "ema_slow": slow,
                    "rsi_above": rsi_th,
                    "adx_above": adx_th,
                },
                exit_conditions={"atr_stop_multiple": 2.0, "ema_cross_down": True},
            )
        )
    return rules


def generate_mean_reversion_grid() -> List[RuleDefinition]:
    """Bollinger-band + RSI mean reversion grid.

    Grid size: 3 lookback periods x 2 std deviations x 3 RSI thresholds
    = 18 combinations.
    """
    bb_lookback_periods = [20, 30, 40]
    bb_std_devs = [2.0, 2.5]
    rsi_oversold_thresholds = [25, 30, 35]

    rules = []
    for lookback, std_dev, rsi_th in product(
        bb_lookback_periods, bb_std_devs, rsi_oversold_thresholds
    ):
        rules.append(
            RuleDefinition(
                strategy_type="mean_reversion",
                entry_conditions={
                    "bb_lookback": lookback,
                    "bb_std": std_dev,
                    "rsi_below": rsi_th,
                },
                # Exit when price crosses back up over the middle band.
                exit_conditions={"bb_cross_middle": True},
            )
        )
    return rules
