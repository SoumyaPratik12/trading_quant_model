"""Sanity-check script for the regime classification engine (Sprint 2).

Per docs/architecture.md §13, this script validates the regime classifier's output
against known historical periods (e.g., 2020 COVID crash, 2021 rally) before
building a strategy leaderboard on top of a potentially invalid signal.

Usage:
    python -m scripts.validate_regime_classifier
"""

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from app.features.compute import add_core_indicators
from app.ingestion.ingest import fetch_ohlcv
from app.regime.classify import (
    build_feature_matrix,
    fit_gmm,
    fit_hmm,
    ensemble_predict,
    REGIME_LABELS,
)


def run_validation():
    """Fetch Nifty 50 data, classify regimes, and plot for visual inspection."""
    print("Fetching Nifty 50 data for regime validation (2019-2023)...")
    nifty_df = fetch_ohlcv(["^NSEI"], "2019-01-01", "2023-12-31")

    print("Computing features...")
    features_df = add_core_indicators(nifty_df)

    print("Building feature matrix and fitting models...")
    feature_matrix = build_feature_matrix(features_df)
    # Align feature matrix with the original dataframe that has NaNs from indicators
    valid_indices = features_df.dropna(subset=["realized_vol_20d", "rolling_sharpe_60d"]).index

    hmm = fit_hmm(feature_matrix)
    gmm = fit_gmm(feature_matrix)

    print("Predicting regimes...")
    labels, confidence = ensemble_predict(hmm, gmm, feature_matrix)

    # Add regime labels to the main DataFrame for plotting
    features_df.loc[valid_indices, "regime"] = labels

    print("Plotting results for visual inspection...")
    fig, ax1 = plt.subplots(figsize=(18, 9), dpi=120)
    ax1.set_title("Nifty 50 Price with Classified Market Regimes (2019-2023)")
    ax1.plot(features_df["ts"], features_df["close"], label="Nifty 50 Close", color="black", alpha=0.7)
    ax1.set_ylabel("Price")

    # Create a color map for regimes
    palette = dict(zip(REGIME_LABELS, sns.color_palette("husl", len(REGIME_LABELS))))
    sns.scatterplot(data=features_df, x="ts", y="close", hue="regime", hue_order=REGIME_LABELS, palette=palette, ax=ax1, s=20)
    plt.legend(title="Regime")
    plt.show()

if __name__ == "__main__":
    run_validation()