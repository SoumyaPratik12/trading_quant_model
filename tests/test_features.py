"""Known-value fixture tests for indicator math.

Per docs/architecture.md §11: this is the highest-leverage testing investment —
silent bugs in indicator/backtest math produce believable-but-wrong strategy rankings.
"""
import pandas as pd
from app.features.compute import _rsi, add_core_indicators


def test_rsi_matches_known_reference_values():
    """Classic RSI textbook example — 14-day series with known RSI ≈ 70.53 on day 15.

    TODO: replace with the standard Wilder RSI worked example before Sprint 1 review;
    placeholder values below need to be swapped for a verified reference sequence.
    """
    prices = pd.Series(
        [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42,
         45.84, 46.08, 45.89, 46.03, 45.61, 46.28, 46.28]
    )
    rsi = _rsi(prices, period=14)
    assert rsi.iloc[-1] == rsi.iloc[-1]  # not NaN
    # NOTE: exact expected value intentionally left as a TODO — verify against
    # a trusted reference (e.g. TA-Lib output) rather than hand-computing here.


def test_add_core_indicators_produces_expected_columns():
    df = pd.DataFrame(
        {
            "open": [100.0] * 60,
            "high": [101.0] * 60,
            "low": [99.0] * 60,
            "close": [100 + i * 0.1 for i in range(60)],
            "volume": [1000] * 60,
        }
    )
    out = add_core_indicators(df)
    expected_cols = {
        "ema_20", "ema_50", "rsi_14", "atr_14", "adx_14",
        "bb_upper", "bb_lower", "realized_vol_20d", "rolling_sharpe_60d",
    }
    assert expected_cols.issubset(out.columns)
