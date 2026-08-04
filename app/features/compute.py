"""Indicator computation — core set from docs/architecture.md §4 (FR-2).

Kept as explicit pandas implementations (not pandas-ta wrappers) for the indicators
where the demo needs to explain the exact formula in an interview; pandas-ta is fine
to lean on for the rest. Swap as needed.
"""
import numpy as np
import pandas as pd


def add_core_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Expects a single-symbol DataFrame sorted by ts, with open/high/low/close/volume columns.

    Adds: ema_{10,20,30,50,100,150}, rsi_14, atr_14, adx_14, bb_upper, bb_lower,
    realized_vol_20d, rolling_sharpe_60d.
    """
    out = df.copy()

    # Spans cover the momentum grid in app.strategy.generate (10/20/30 x 50/100/150)
    # plus the core ema_20/ema_50 used elsewhere in the pipeline.
    for span in (10, 20, 30, 50, 100, 150):
        out[f"ema_{span}"] = out["close"].ewm(span=span, adjust=False).mean()

    out["rsi_14"] = _rsi(out["close"], period=14)
    out["atr_14"] = _atr(out, period=14)
    out["adx_14"] = _adx(out, period=14)

    rolling_mean = out["close"].rolling(20).mean()
    rolling_std = out["close"].rolling(20).std()
    out["bb_upper"] = rolling_mean + 2 * rolling_std
    out["bb_lower"] = rolling_mean - 2 * rolling_std

    daily_returns = out["close"].pct_change()
    out["realized_vol_20d"] = daily_returns.rolling(20).std() * (252 ** 0.5)
    out["rolling_sharpe_60d"] = (
        daily_returns.rolling(60).mean() / daily_returns.rolling(60).std() * (252 ** 0.5)
    )

    return out


def _rma(series: pd.Series, period: int) -> pd.Series:
    """Wilder's Moving Average — EMA with alpha = 1/period (matches pandas-ta)."""
    return series.ewm(alpha=1 / period, adjust=False).mean()


def _rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)

    avg_gain = _rma(gain, period)
    avg_loss = _rma(loss, period)
    return 100 * avg_gain / (avg_gain + avg_loss)


def _true_range(df: pd.DataFrame, prenan: bool = False) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    if prenan:
        true_range = true_range.copy()
        true_range.iloc[:1] = np.nan
    return true_range


def _atr(df: pd.DataFrame, period: int, prenan: bool = False) -> pd.Series:
    """Average True Range using Wilder's smoothing (pandas-ta compatible).

    Seeds the RMA with the SMA of the first `period` true-range values, matching
    pandas-ta's default `presma=True` behavior.
    """
    tr = _true_range(df, prenan=prenan).astype(float)
    sma_seed = tr.iloc[0:period].mean()
    tr.iloc[: period - 1] = np.nan
    tr.iloc[period - 1] = sma_seed
    return _rma(tr, period)


def _adx(df: pd.DataFrame, period: int) -> pd.Series:
    """Average Directional Index using Wilder's smoothing (pandas-ta compatible)."""
    atr = _atr(df, period, prenan=True)
    k = 100 / atr

    up_move = df["high"].diff()
    down_move = df["low"].shift(1) - df["low"]
    # Keep leading NaNs from .diff() — zeroing them changes Wilder RMA seeding vs pandas-ta.
    plus_dm = ((up_move > down_move) & (up_move > 0)) * up_move
    minus_dm = ((down_move > up_move) & (down_move > 0)) * down_move
    plus_dm = plus_dm.mask(plus_dm.abs() < np.finfo(float).eps, 0.0)
    minus_dm = minus_dm.mask(minus_dm.abs() < np.finfo(float).eps, 0.0)

    plus_di = k * _rma(plus_dm, period)
    minus_di = k * _rma(minus_dm, period)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)
    return _rma(dx, period)
