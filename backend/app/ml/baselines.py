"""Training-only majority, identity, and initial-state-proportion baselines."""
import numpy as np


def proportions(grids, identities):
    # All features are measured from G0; requested generation density is excluded.
    states = np.stack([(grids == s).mean(axis=(1, 2)) for s in range(3)], axis=1)
    return np.column_stack((states, identities == 0, identities == 1)).astype(float)


def fit_baselines(examples):
    labels = examples.labels.astype(float)
    features = proportions(examples.grids, examples.identities)
    mean, scale = features.mean(axis=0), features.std(axis=0)
    scale[scale < 1e-8] = 1
    design = np.column_stack((np.ones(len(features)), (features - mean) / scale))
    coefficients = np.zeros(design.shape[1])
    penalty = np.eye(design.shape[1]) * .01
    penalty[0, 0] = 0
    # Regularized logistic regression via Newton updates, avoiding another dependency.
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(design @ coefficients, -30, 30)))
        gradient = design.T @ (p - labels) / len(labels) + penalty @ coefficients
        hessian = (design.T * (p * (1 - p))) @ design / len(labels) + penalty
        step = np.linalg.solve(hessian + np.eye(len(coefficients)) * 1e-10, gradient)
        coefficients -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    return dict(majority_probability=float(labels.mean()),
                identity_probabilities=[float(labels[examples.identities == i].mean()) for i in range(2)],
                proportion_mean=mean.tolist(), proportion_scale=scale.tolist(),
                proportion_coefficients=coefficients.tolist(), l2=.01)


def baseline_probabilities(baselines, examples):
    features = proportions(examples.grids, examples.identities)
    scaled = (features - np.array(baselines["proportion_mean"])) / np.array(baselines["proportion_scale"])
    design = np.column_stack((np.ones(len(features)), scaled))
    return {
        "majority": np.full(len(features), baselines["majority_probability"]),
        "identity": np.array(baselines["identity_probabilities"])[examples.identities],
        "proportions": 1 / (1 + np.exp(-np.clip(design @ np.array(baselines["proportion_coefficients"]), -30, 30))),
    }
