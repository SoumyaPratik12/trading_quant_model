"""OHLCV ingestion — MVP source is yfinance; swap to Dhan API for live/Indian-specific coverage.

See docs/architecture.md §4 (FR-1) and §13 (data-source coverage assumption to validate first).
"""
from datetime import datetime
from typing import List

import pandas as pd
import yfinance as yf


def fetch_ohlcv(symbols: List[str], start_date: str, end_date: str) -> pd.DataFrame:
    """Fetch daily OHLCV for a list of NSE symbols (expects '.NS' suffix for yfinance).

    Returns a long-format DataFrame: symbol, ts, open, high, low, close, volume.
    Raises if any symbol returns no data — silent gaps are how backtests get quietly wrong.
    """
    frames = []
    for symbol in symbols:
        data = yf.download(symbol, start=start_date, end=end_date, progress=False)
        if data.empty:
            raise ValueError(f"No data returned for {symbol} in range {start_date}–{end_date}")
        data = data.reset_index().rename(
            columns={
                "Date": "ts",
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Close": "close",
                "Volume": "volume",
            }
        )
        data["symbol"] = symbol
        frames.append(data[["symbol", "ts", "open", "high", "low", "close", "volume"]])

    return pd.concat(frames, ignore_index=True)


def nifty50_universe() -> List[str]:
    """Placeholder constituent list — replace with a maintained source before Sprint 1 ends.

    TODO: pull from NSE's published index constituent list rather than hardcoding,
    since Nifty 50 membership changes periodically.
    """
    raise NotImplementedError(
        "Load Nifty 50 constituents from a maintained source (NSE index file or Dhan API) "
        "before wiring this into the ingest endpoint."
    )
