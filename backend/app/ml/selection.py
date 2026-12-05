"""Predeclared validation-only threshold and architecture selection."""
import numpy as np

from app.ml.metrics import binary_metrics


def choose_threshold(labels, probabilities_by_seed, grid):
    candidates = []
    for threshold in grid:
        scores = [binary_metrics(labels, p, threshold)["macro_f1"] for p in probabilities_by_seed]
        candidates.append(dict(threshold=threshold, mean_macro_f1=float(np.mean(scores)), scores=scores))
    return min(candidates, key=lambda row: (-row["mean_macro_f1"], abs(row["threshold"] - .5), row["threshold"]))


def choose_architecture(results):
    return min(results, key=lambda name: (-results[name]["mean_macro_f1"], results[name]["parameter_count"], name))
