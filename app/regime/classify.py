"""Regime classification: HMM + GMM ensemble vote.

See docs/architecture.md §4 (FR-3) and §13 — sanity-check the output against known
historical periods (2020 COVID crash, 2021 rally) before trusting the leaderboard
that gets built on top of it.
"""
from typing import Tuple

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from sklearn.mixture import GaussianMixture

REGIME_LABELS = ["bull", "bear", "sideways", "high_vol", "low_vol"]


def build_feature_matrix(features_df: pd.DataFrame) -> np.ndarray:
    """Select the feature columns the regime models train on.

    Kept deliberately small (returns + realized vol) — a wider feature set doesn't
    obviously help HMM/GMM and makes the ensemble harder to explain via SHAP later.
    """
    cols = ["realized_vol_20d", "rolling_sharpe_60d"]
    matrix = features_df[cols].dropna()
    return matrix.values


def fit_hmm(feature_matrix: np.ndarray, n_states: int = 5) -> GaussianHMM:
    model = GaussianHMM(n_components=n_states, covariance_type="diag", n_iter=200, random_state=42)
    model.fit(feature_matrix)
    return model


def fit_gmm(feature_matrix: np.ndarray, n_components: int = 5) -> GaussianMixture:
    model = GaussianMixture(n_components=n_components, covariance_type="diag", random_state=42)
    model.fit(feature_matrix)
    return model


def ensemble_predict(
    hmm: GaussianHMM, gmm: GaussianMixture, feature_matrix: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    """Returns (state_labels, confidence) — confidence is the fraction of the two
    models agreeing, weighted by each model's own posterior probability.

    NOTE: raw HMM/GMM states are unordered integers, not regime names. Mapping
    state index -> {bull, bear, sideways, high_vol, low_vol} requires a labeling
    step based on each state's mean return/volatility — not yet implemented here.
    This is the first thing to build and validate in Sprint 2.
    """
    raise NotImplementedError(
        "Implement state-to-regime-label mapping (by inspecting each state's mean "
        "return and volatility) before wiring this into the API — unlabeled integer "
        "states are not useful to a dashboard user."
    )
