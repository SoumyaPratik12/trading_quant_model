"""Known-value fixture tests for ATR and ADX indicators.

Following the principle from docs/architecture.md §11, these tests validate our
internal calculations against a trusted reference library (pandas-ta) to prevent
silent bugs in the feature engineering module.
"""
import numpy as np
import pandas as pd
import pandas_ta as ta

from app.features.compute import _atr, _adx

# A sample OHLCV DataFrame for testing indicators
SAMPLE_DATA = pd.DataFrame({
    'open': [100, 101, 102, 101, 103, 105, 104, 106, 107, 108, 107, 108, 109, 110, 109, 111, 112, 110, 111, 113],
    'high': [102, 103, 104, 103, 105, 106, 106, 108, 109, 110, 109, 110, 111, 112, 111, 113, 114, 112, 113, 115],
    'low': [99, 100, 101, 100, 102, 104, 103, 105, 106, 107, 106, 107, 108, 109, 108, 110, 111, 109, 110, 112],
    'close': [101, 102, 103, 102, 104, 105, 105, 107, 108, 109, 108, 109, 110, 111, 110, 112, 113, 111, 112, 114],
    'volume': [1000] * 20
})


def test_atr_matches_reference():
    """Verify internal ATR calculation against pandas-ta's implementation."""
    period = 14

    # Calculate expected ATR using the trusted library
    expected_atr = ta.atr(SAMPLE_DATA["high"], SAMPLE_DATA["low"], SAMPLE_DATA["close"], length=period)

    # Calculate ATR using our internal function
    actual_atr = _atr(SAMPLE_DATA, period=period)

    # Compare the last, non-NaN value. Both should use Wilder's smoothing.
    np.testing.assert_almost_equal(actual_atr.iloc[-1], expected_atr.iloc[-1], decimal=10)


def test_adx_matches_reference():
    """Verify internal ADX calculation against pandas-ta's implementation."""
    period = 14

    # Calculate expected ADX using the trusted library
    expected_adx_df = ta.adx(SAMPLE_DATA["high"], SAMPLE_DATA["low"], SAMPLE_DATA["close"], length=period)

    # Calculate ADX using our internal function
    actual_adx = _adx(SAMPLE_DATA, period=period)

    # Compare the last, non-NaN ADX value.
    np.testing.assert_almost_equal(actual_adx.iloc[-1], expected_adx_df[f'ADX_{period}'].iloc[-1], decimal=10)