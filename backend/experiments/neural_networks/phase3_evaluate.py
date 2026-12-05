"""One frozen evaluation pass on both unseen cohorts; no fitting or selection."""
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

from app.ml.baselines import baseline_probabilities
from app.ml.data import Examples, load_examples
from app.ml.encoding import encode_initials
from app.ml.metrics import binary_metrics, grouped_metrics
from app.ml.predict import Predictor
from app.ml.service import PredictionService
from experiments.neural_networks.phase3_data import ROOT, REPORT, DATA_ROOT, RUN_ROOT, digest
from experiments.paths import recorded_path

SCALARS = ("accuracy", "precision", "recall", "f1", "macro_f1", "balanced_accuracy", "positive_prediction_rate")


def mean_std(rows):
    result = {}
    for group in ("overall", "by_automaton", "by_density"):
        if group == "overall":
            subsets = {"overall": [r[group] for r in rows]}
        else:
            subsets = {k: [r[group][k] for r in rows] for k in rows[0][group]}
        result[group] = {key: {metric: dict(mean=float(np.mean([r[metric] for r in values])),
            std=float(np.std([r[metric] for r in values], ddof=1)) if len(values) > 1 else 0.)
            for metric in SCALARS} for key, values in subsets.items()}
    return result


def benchmark(model, x, identity):
    result = {}
    with torch.inference_mode():
        for batch in (1, 128):
            grids, ids = x[:batch], identity[:batch]
            for _ in range(10):
                model(grids, ids)
            start = perf_counter()
            for _ in range(100):
                model(grids, ids)
            milliseconds = (perf_counter() - start) * 10
            result[str(batch)] = dict(batch_ms=milliseconds, per_example_ms=milliseconds / batch)
    return result


def bootstrap_difference(examples, first, threshold, baseline, baseline_threshold):
    rng = np.random.default_rng(2027)
    groups = [np.flatnonzero((examples.identities == i) & (examples.densities == q))
              for i in (0, 1) for q in (.05, .1)]
    differences = []
    for _ in range(1000):
        ids = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])
        differences.append(binary_metrics(examples.labels[ids], first[ids], threshold)["macro_f1"]
                           - binary_metrics(examples.labels[ids], baseline[ids], baseline_threshold)["macro_f1"])
    return dict(macro_f1_difference_percentile_95=np.quantile(differences, [.025, .975]).tolist(),
                replicates=1000, seed=2027, strata="automaton x requested density", training_seed=42)


def run():
    destination = REPORT / "evaluation.json"
    marker = REPORT / "evaluation_started.json"
    if destination.exists() or marker.exists():
        raise FileExistsError("evaluation already started; refusing another held-out pass")
    selection = json.loads((REPORT / "selection.json").read_text())
    protocol = json.loads((REPORT / "protocol.json").read_text())
    reference_protocol = json.loads((REPORT / "reference_protocol.json").read_text())
    if (selection.get("reference_protocol_sha256", digest(REPORT / "reference_protocol.json")) != digest(REPORT / "reference_protocol.json")
            or digest(recorded_path(reference_protocol["reference_checkpoint"])) != reference_protocol["reference_sha256"]):
        raise ValueError("preserved Phase 2 reference changed")
    if (selection["protocol_sha256"] != digest(REPORT / "protocol.json")
            or selection["diagnostics_sha256"] != digest(REPORT / "diagnostics_protocol.json")
            or selection["development_manifest_sha256"] != digest(REPORT / "development.json")
            or selection["confirmatory_manifest_sha256"] != digest(REPORT / "confirmatory.json")):
        raise ValueError("frozen selection/protocol/data changed")
    for architecture in selection["architectures"].values():
        for item in architecture["runs"]:
            if digest(recorded_path(item["checkpoint"])) != item["sha256"]:
                raise ValueError("checkpoint changed after selection")
    marker.write_text(json.dumps(dict(selection_sha256=digest(REPORT / "selection.json"),
                                     reference_protocol_sha256=digest(REPORT / "reference_protocol.json"),
                                     note="Written before any model prediction on either held-out cohort"), indent=2) + "\n")
    torch.set_num_threads(protocol["threads"])
    final = dict(selection_sha256=digest(REPORT / "selection.json"), cohorts={}, timings={})
    deployment = selection["selected_architecture"]
    final_selected_metrics = {}
    for cohort in ("development", "confirmatory"):
        splits = ("test",) if cohort == "development" else ("train", "validation", "test")
        pieces, _, _ = load_examples(DATA_ROOT / cohort,
                                    REPORT / f"{cohort}.json", splits=splits, allow_confirmatory=cohort == "confirmatory")
        examples = Examples(*[np.concatenate([getattr(pieces[s], k) for s in splits])
            for k in ("grids", "labels", "identities", "densities")], [key for s in splits for key in pieces[s].keys])
        x, identity = encode_initials(examples.grids, examples.identities)
        baseline_prob = baseline_probabilities(selection["baselines"], examples)
        baseline_metrics = {name: grouped_metrics(examples, p, selection["baseline_thresholds"][name]["threshold"])
                            for name, p in baseline_prob.items()}
        reference = Predictor(recorded_path(reference_protocol["reference_checkpoint"]))
        with torch.inference_mode():
            reference_probability = torch.sigmoid(reference.model(x, identity)).numpy()
        reference_metrics = grouped_metrics(examples, reference_probability, .5)
        models, all_probabilities = {}, {}
        for name, architecture in selection["architectures"].items():
            individual = []
            for item in architecture["runs"]:
                predictor = Predictor(recorded_path(item["checkpoint"]))
                with torch.inference_mode():
                    probabilities = torch.sigmoid(predictor.model(x, identity)).numpy()
                metrics = grouped_metrics(examples, probabilities, architecture["threshold"])
                individual.append(dict(seed=item["seed"], metrics=metrics,
                                       fixed_half_metrics=grouped_metrics(examples, probabilities, .5)))
                all_probabilities[f"{name}:{item['seed']}"] = probabilities.tolist()
                if cohort == "confirmatory":
                    final["timings"][f"{name}:{item['seed']}"] = benchmark(predictor.model, x, identity)
                if name == deployment and item["seed"] == 42:
                    final_selected_metrics[cohort] = metrics
            models[name] = dict(individual=individual, summary=mean_std([row["metrics"] for row in individual]))
        selected_probability = np.array(all_probabilities[f"{deployment}:42"])
        comparator = selection["baseline_comparator"]
        uncertainty = bootstrap_difference(examples, selected_probability, selection["architectures"][deployment]["threshold"],
            baseline_prob[comparator], selection["baseline_thresholds"][comparator]["threshold"]) if cohort == "confirmatory" else None
        final["cohorts"][cohort] = dict(count=len(examples.labels), models=models, baselines=baseline_metrics,
            preserved_phase2_reference=reference_metrics, preserved_phase2_probabilities=reference_probability.tolist(),
            keys=examples.keys, labels=examples.labels.tolist(), identities=examples.identities.tolist(),
            densities=examples.densities.tolist(), probabilities=all_probabilities,
            baseline_probabilities={name: p.tolist() for name, p in baseline_prob.items()},
            paired_bootstrap_vs_validation_selected_baseline=uncertainty)
    selected_run = next(r for r in selection["architectures"][deployment]["runs"] if r["seed"] == 42)
    payload = torch.load(recorded_path(selected_run["checkpoint"]), map_location="cpu", weights_only=True)
    payload["metadata"].update(threshold=selection["architectures"][deployment]["threshold"],
        training_seed=42, selected_by="mean validation macro F1 across three seeds", calibrated=False,
        selected_checkpoint_sha256=selected_run["sha256"], validation_selection=selection["architectures"][deployment],
        cohort_manifest_hashes={k: digest(REPORT / f"{k}.json") for k in ("development", "confirmatory")},
        evaluation_metrics=final_selected_metrics, software=payload["config"])
    selected_dir = RUN_ROOT / "selected"
    selected_dir.mkdir()
    torch.save(payload, selected_dir / "model.pt")
    (selected_dir / "metadata.json").write_text(json.dumps(payload["metadata"], indent=2) + "\n", encoding="utf-8")
    final["selected_checkpoint"] = dict(path=str((selected_dir / "model.pt").relative_to(ROOT)).replace("\\", "/"),
        sha256=digest(selected_dir / "model.pt"), architecture=deployment, seed=42,
        threshold=payload["metadata"]["threshold"])
    destination.write_text(json.dumps(final, indent=2) + "\n", encoding="utf-8")
    dashboard = dict(version="celllab.p2.dashboard.v1", capabilities=PredictionService(selected_dir / "model.pt").capabilities(),
        data=json.loads((REPORT / "data_audit.json").read_text()), selection=selection,
        cohorts={k: {"count": v["count"], "models": v["models"], "baselines": v["baselines"]} for k, v in final["cohorts"].items()},
        selected_checkpoint=final["selected_checkpoint"],
        learning_curves={str(seed): json.loads((REPORT / "training" / deployment / str(seed) / "training.json").read_text())["history"]
                         for seed in protocol["training_seeds"]},
        limitations=["Uncalibrated model probabilities", "Known rules/20x20/N=20 only", "No GUI/API implemented",
                     "Spatial ablation is diagnostic, not counterfactual ground truth", "Finite cohorts and three training seeds"])
    (REPORT / "dashboard.json").write_text(json.dumps(dashboard, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(final["selected_checkpoint"], indent=2), flush=True)
    for cohort in final["cohorts"]:
        print(cohort, json.dumps(final["cohorts"][cohort]["models"][deployment]["summary"]["overall"]), flush=True)


if __name__ == "__main__":
    run()
