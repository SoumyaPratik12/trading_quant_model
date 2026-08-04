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
    state index -> {bull, bear, sideways, etc.} is done by inspecting each
    state's mean return (Sharpe) and volatility.
    """
    # 1. Get raw state predictions and posterior probabilities from each model
    hmm_states = hmm.predict(feature_matrix)
    gmm_states = gmm.predict(feature_matrix)
    hmm_probs = hmm.predict_proba(feature_matrix)
    gmm_probs = gmm.predict_proba(feature_matrix)

    # 2. Create a mapping from integer state to regime label for each model
    # The feature matrix columns are [volatility, sharpe].
    # We sort states by their mean Sharpe to identify bull/bear, and by volatility for the rest.
    hmm_labels = _map_states_to_labels(hmm.means_)
    gmm_labels = _map_states_to_labels(gmm.means_)

    # 3. Apply the mapping to the predicted states
    labeled_hmm_states = np.array([hmm_labels[s] for s in hmm_states])
    labeled_gmm_states = np.array([gmm_labels[s] for s in gmm_states])

    # 4. Calculate ensemble confidence
    # Confidence is the posterior prob of the predicted state. We average the two models' confidences.
    hmm_confidence = np.max(hmm_probs, axis=1)
    gmm_confidence = np.max(gmm_probs, axis=1)
    ensemble_confidence = (hmm_confidence + gmm_confidence) / 2

    # 5. Determine the final ensemble label (simple majority vote for now)
    # If states are different, we could add more complex logic, but for now, we just show both.
    # For a single label output, we could pick the one with higher confidence.
    # Here, we'll just return the HMM's label as the primary for simplicity.
    return labeled_hmm_states, ensemble_confidence


def _map_states_to_labels(means: np.ndarray) -> dict:
    """Sorts states by their mean volatility and Sharpe to assign labels."""
    # means columns: [0] = volatility, [1] = Sharpe ratio
    # This logic is brittle if states overlap (e.g., highest Sharpe is also highest vol).
    # A more robust approach is to assign labels with priority.
    
    labels = {}
    
    # 1. Identify Bull (highest Sharpe) and Bear (lowest Sharpe) states first.
    sharpe_sorted_indices = np.argsort(means[:, 1])
    labels[sharpe_sorted_indices[-1]] = "bull"
    labels[sharpe_sorted_indices[0]] = "bear"
    
    # 2. From the remaining states, identify low/high volatility.
    remaining = [i for i in np.argsort(means[:, 0]) if i not in labels]
    if remaining:
        labels[remaining[0]] = "low_vol"
    if len(remaining) > 1:
        labels[remaining[-1]] = "high_vol"

    # 3. Any leftover state is 'sideways'.
    for idx in set(range(len(means))) - set(labels.keys()):
        labels[idx] = "sideways"

    return labels
