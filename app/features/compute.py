"""Indicator computation — core set from docs/architecture.md §4 (FR-2).

Kept as explicit pandas implementations (not pandas-ta wrappers) for the indicators
where the demo needs to explain the exact formula in an interview; pandas-ta is fine
to lean on for the rest. Swap as needed.
"""
import pandas as pd


def add_core_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Expects a single-symbol DataFrame sorted by ts, with open/high/low/close/volume columns.

    Adds: ema_20, ema_50, rsi_14, atr_14, adx_14, bb_upper, bb_lower,
    realized_vol_20d, rolling_sharpe_60d.
    """
    out = df.copy()

    out["ema_20"] = out["close"].ewm(span=20, adjust=False).mean()
    out["ema_50"] = out["close"].ewm(span=50, adjust=False).mean()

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


def _rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _atr(df: pd.DataFrame, period: int) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return true_range.rolling(period).mean()


def _adx(df: pd.DataFrame, period: int) -> pd.Series:
    """Simplified ADX. Validate against a reference implementation (e.g. pandas-ta)
    before trusting it in the leaderboard — ADX has enough edge cases (Wilder's
    smoothing vs simple rolling) that a quiet mismatch would misrank strategies.
    """
    up_move = df["high"].diff()
    down_move = -df["low"].diff()
    plus_dm = up_move.where((up_move > down_move) & (up_move > 0), 0.0)
    minus_dm = down_move.where((down_move > up_move) & (down_move > 0), 0.0)
    atr = _atr(df, period)
    plus_di = 100 * (plus_dm.rolling(period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(period).mean() / atr)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)
    return dx.rolling(period).mean()
