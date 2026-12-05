"""Binary metrics with explicit support and confusion-matrix ordering."""
import numpy as np

from app.ml.contract import AUTOMATA


def binary_metrics(labels, probabilities, threshold=.5):
    labels = np.asarray(labels)
    probabilities = np.asarray(probabilities)
    if (labels.ndim != 1 or not len(labels) or probabilities.shape != labels.shape
            or not np.all(np.isin(labels, [0, 1])) or not np.isfinite(probabilities).all()
            or np.any((probabilities < 0) | (probabilities > 1)) or not 0 <= threshold <= 1):
        raise ValueError("invalid binary labels, probabilities or threshold")
    predicted = probabilities >= threshold
    tp = int(np.sum((labels == 1) & predicted))
    tn = int(np.sum((labels == 0) & ~predicted))
    fp = int(np.sum((labels == 0) & predicted))
    fn = int(np.sum((labels == 1) & ~predicted))
    positive_f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.
    negative_f1 = 2 * tn / (2 * tn + fp + fn) if 2 * tn + fp + fn else 0.
    sensitivity = tp / (tp + fn) if tp + fn else 0.
    specificity = tn / (tn + fp) if tn + fp else 0.
    return dict(accuracy=(tp + tn) / len(labels), precision=tp / (tp + fp) if tp + fp else 0.,
                recall=tp / (tp + fn) if tp + fn else 0.,
                f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.,
                macro_f1=(positive_f1 + negative_f1) / 2,
                balanced_accuracy=(sensitivity + specificity) / 2,
                positive_prediction_rate=float(predicted.mean()),
                confusion_matrix=[[tn, fp], [fn, tp]], support={"negative": tn + fp, "positive": tp + fn},
                count=len(labels))


def grouped_metrics(examples, probabilities, threshold=.5):
    result = {"overall": binary_metrics(examples.labels, probabilities, threshold), "by_automaton": {}, "by_density": {}}
    for index, name in enumerate(AUTOMATA):
        mask = examples.identities == index
        result["by_automaton"][name] = binary_metrics(examples.labels[mask], probabilities[mask], threshold)
        for density in np.unique(examples.densities[mask]):
            selected = mask & (examples.densities == density)
            result["by_density"][f"{name}:{density:g}"] = binary_metrics(examples.labels[selected], probabilities[selected], threshold)
    return result
