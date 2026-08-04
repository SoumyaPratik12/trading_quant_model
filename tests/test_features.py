"""Known-value fixture tests for indicator math.

Per docs/architecture.md §11: this is the highest-leverage testing investment —
silent bugs in indicator/backtest math produce believable-but-wrong strategy rankings.
"""
import pandas as pd
import numpy as np
import pandas_ta as ta
from app.features.compute import _rsi, add_core_indicators


def test_rsi_matches_known_reference_values():
    """Verify internal RSI calculation against a trusted library (pandas-ta).
    
    The internal `_rsi` function was fixed to use Wilder's smoothing (RMA), which
    is the standard. This test asserts that our implementation converges with
    the reference `pandas-ta` implementation, which also uses RMA by default.
    """
    prices = pd.Series(
        [
            44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84,
            46.08, 45.89, 46.03, 45.61, 46.28, 46.28,
        ]
    )
    # Calculate expected RSI using the trusted library
    expected_rsi = ta.rsi(prices, length=14)
    # Calculate RSI using our internal function
    actual_rsi = _rsi(prices, period=14)
    # Compare the last, non-NaN value. A tight tolerance is used as both should be using Wilder's RMA.
    np.testing.assert_almost_equal(actual_rsi.iloc[-1], expected_rsi.iloc[-1], decimal=12)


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
