"""Render frozen measured results and learning curves without refitting anything."""
import csv
import json
from pathlib import Path

import numpy as np

from experiments.neural_networks.phase3_data import ROOT, REPORT, RUN_ROOT, digest


def run():
    target = ROOT.parent / 'docs/experiments/neural_networks' / REPORT.name / 'REPORT.md'
    if target.exists():
        raise FileExistsError(target)
    selection = json.loads((REPORT / "selection.json").read_text())
    evaluation = json.loads((REPORT / "evaluation.json").read_text())
    audit = json.loads((REPORT / "data_audit.json").read_text())
    protocol = json.loads((REPORT / "protocol.json").read_text())
    checkpoint_path = str((RUN_ROOT / "selected/model.pt").relative_to(ROOT)).replace("\\", "/")
    results_path = str(REPORT.relative_to(ROOT)).replace("\\", "/")
    with (REPORT / "counts.csv").open(newline="", encoding="utf-8") as file:
        counts = list(csv.DictReader(file))
    lines = ["# P2 Phase 3 measured experiment", "", "## Diagnosis and controls", "",
        "Phase 2 showed measured overfitting (epoch-12 validation BCE .5501, epoch-24 .6102 while training BCE fell to .4065), "
        "strong class imbalance and Brain .10 recall 2/22. Its 56,545 parameters versus 840 training histories is a capacity/data "
        "concern, not proof of the cause. Max pooling can discard local arrangements; whether that matters is a hypothesis. "
        "State-order one-hot encoding and adjacent-frame labels remain appropriate. No P1 code or codecs were duplicated.", "",
        "The shared Phase 2 trainer, P1 loader/generator, preprocessing, encoding, metrics and baselines were reused. "
        "The original architecture is unchanged. The compact family changes pooling, head size and regularization together, "
        "so the study does not isolate a causal pooling effect.", "", "## Frozen protocol", "",
        "Training seeds 42/123/2026; Adam .001 for original, AdamW .001/weight decay .001 for other models; "
        "dropout .2 in compact/hybrid/MLP heads. Batch 64, maximum 60 epochs, patience 12, CPU two threads. "
        "Unweighted BCE for all; no resampling. Checkpoints minimize validation BCE. One validation-selected threshold per "
        "architecture maximizes mean macro F1 across three seeds on the fixed .20:.05:.80 grid. Ties prefer .5 proximity, "
        "then the lower threshold. Architecture ties prefer fewer parameters then lexical name. Deployment seed is always 42. "
        "Baseline normalization/coefficients use training only; baseline thresholds use validation only. "
        "No confirmatory prediction preceded the frozen selection. All candidates share the same held-out examples.", "",
        f"Protocol SHA-256: `{digest(REPORT / 'protocol.json')}`. Selection SHA-256: `{digest(REPORT / 'selection.json')}`.", "",
        "Reference evaluation was separately frozen before held-out predictions: the preserved Phase 2 checkpoint is evaluated "
        "on both new cohorts at .5, with original CNN also reported at .5 to distinguish threshold changes. "
        "Original Phase 2 results on its old test set (.7167 accuracy/.7848 binary F1) are not a controlled comparison.", "",
        "## Dataset", "", f"{audit['count']} new independent histories, including 4,800 development (3,360/720/720) "
        f"and 600 confirmatory-only. G0-G21, 20x20, N=20 inclusive fixed-point semantics. "
        f"Generation/export {audit['generation_seconds']:.3f} s; {audit['storage_bytes']:,} bytes. "
        f"No exact or D4-equivalent initials within/across sources/cohorts or against {audit['historical_initials']} earlier initials. "
        "Native P1 split names in the confirmatory exports are provenance only: all 600 are test-only. "
        "No difficult examples were removed. D4 is valid for these square, isotropic fixed-boundary rules; "
        "translations are not boundary-preserving symmetries and were not treated as duplicates.", "",
        "| Cohort | Automaton | Density | Native split | Positive | Negative |", "|---|---|---:|---|---:|---:|"]
    lines += [f"| {r['cohort']} | {r['automaton']} | {r['density']} | {r['native_split']} | {r['positive']} | {r['negative']} |" for r in counts]
    lines += ["", "Dense P1 archives and float32 one-hot tensors are used in training. Sparse storage reduces bytes for mostly-zero "
        "grids but ordinary PyTorch Conv2d/Linear computation here is dense; P1 sparse/packed codecs are unchanged and are not "
        "specialized sparse neural-network operators.", "", "## Architectures and validation selection", "",
        "Original: unchanged Phase 2 3→16→32 convolutions/max-pools and 802→64→1 head. Compact: 3→12→16 "
        "3x3 convolutions before a single 5x5 average pool, then 258→32→1 dropout head. Hybrid: same compact spatial "
        "features plus three G0 state proportions, standardized using training-only moments, 261→32→1 head. "
        "MLP: flattened 1,200 one-hot grid entries plus identity, 1202→32→16→1 with dropout. "
        "The MLP lacks convolutional locality/weight sharing; it is a controlled candidate, not a universal test of MLP capability.", "",
        "| Architecture | Parameters | Threshold | Validation macro F1 mean ± sample SD | Training seconds total |", "|---|---:|---:|---:|---:|"]
    for name, row in selection["architectures"].items():
        lines.append(f"| {name} | {row['parameter_count']:,} | {row['threshold']:.2f} | {row['mean_macro_f1']:.4f} ± {np.std(row['scores'], ddof=1):.4f} | {sum(r['training_seconds'] for r in row['runs']):.3f} |")
    lines += ["", f"Selected architecture: **{selection['selected_architecture']}**, fixed seed **42**. "
        "Selection is based on validation, not which seed/architecture wins the confirmatory comparison.", "",
        "| Architecture | Seed | Best epoch | Training seconds | Validation macro F1 |", "|---|---:|---:|---:|---:|"]
    for name, row in selection["architectures"].items():
        for item, score in zip(row["runs"], row["scores"]):
            lines.append(f"| {name} | {item['seed']} | {item['best_epoch']} | {item['training_seconds']:.3f} | {score:.4f} |")
    for cohort, results in evaluation["cohorts"].items():
        lines += ["", f"## {cohort} held-out results (n={results['count']})", "",
            "Values for NN rows are mean ± sample SD across training seeds. Baselines are deterministic (SD=0). "
            "Binary F1 is positive-class F1; macro F1 averages the two class F1 scores. "
            "Confusion matrices use true rows [0,1], predicted columns [0,1].", "",
            "| Method | Accuracy | Precision | Recall | Binary F1 | Macro F1 | Balanced accuracy | Positive prediction rate |",
            "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for name, row in results["models"].items():
            overall = row["summary"]["overall"]["overall"]
            lines.append("| " + name + " | " + " | ".join(f"{overall[k]['mean']:.4f} ± {overall[k]['std']:.4f}" for k in
                ("accuracy", "precision", "recall", "f1", "macro_f1", "balanced_accuracy", "positive_prediction_rate")) + " |")
        for name, row in {**results["baselines"], "preserved_phase2": results["preserved_phase2_reference"]}.items():
            lines.append("| " + name + " | " + " | ".join(f"{row['overall'][k]:.4f}" for k in
                ("accuracy", "precision", "recall", "f1", "macro_f1", "balanced_accuracy", "positive_prediction_rate")) + " |")
        lines += ["", "Per-seed, per-automaton and per-density full metrics, confusion matrices and support are in "
                  "`evaluation.json`; selected seed-42 subgroups are shown below.", "",
                  "| Selected seed-42 group | Accuracy | Precision | Recall | Binary F1 | Macro F1 | TN/FP/FN/TP | Negative/positive support |",
                  "|---|---:|---:|---:|---:|---:|---|---|"]
        chosen = next(r for r in results["models"][selection["selected_architecture"]]["individual"] if r["seed"] == 42)["metrics"]
        groups = {"overall": chosen["overall"], **chosen["by_automaton"], **chosen["by_density"]}
        for group, row in groups.items():
            matrix = row["confusion_matrix"]
            lines.append(f"| {group} | " + " | ".join(f"{row[k]:.4f}" for k in ("accuracy", "precision", "recall", "f1", "macro_f1"))
                + f" | {matrix[0][0]}/{matrix[0][1]}/{matrix[1][0]}/{matrix[1][1]} | {row['support']['negative']}/{row['support']['positive']} |")
        if cohort == "confirmatory":
            lines += ["", "Paired bootstrap (selected seed 42 minus validation-selected baseline "
                f"`{selection['baseline_comparator']}`), macro F1 difference 95% percentile interval: "
                f"{results['paired_bootstrap_vs_validation_selected_baseline']['macro_f1_difference_percentile_95']}. "
                "This quantifies example-sampling uncertainty conditional on this training run; it does not include full training-set/seed uncertainty."]
    lines += ["", "## Spatial diagnostic and interpretation", "",
        "Shuffling uses validation only, fixed RNG 31415, preserving G0 state counts and identity. Scores after shuffling "
        "are against ORIGINAL labels: they diagnose broken input/label correspondence, not the actual phenomenon label "
        "of the altered initial condition. Changes in probability alone do not prove useful spatial prediction. "
        "The proportion baseline is exactly invariant to this operation.", "",
        "| Architecture | Original validation macro F1 | Shuffled/original-label macro F1 | Mean absolute probability change |", "|---|---:|---:|---:|"]
    for name, row in selection["architectures"].items():
        diag = row["validation_spatial_ablation"]
        lines.append(f"| {name} | " + " | ".join(f"{np.mean([r[k] for r in diag]):.4f}" for k in
            ("original_macro_f1", "shuffled_original_label_macro_f1", "mean_absolute_probability_change")) + " |")
    lines += ["", "Use confirmatory NN/baseline comparisons on identical inputs, not shuffle sensitivity alone, when "
        "assessing spatial value. The original model's expanded-data results can be compared on the same fresh cohort "
        "with the preserved Phase 2 model. The evaluation JSON also stores every new model's fixed-.5 metrics. "
        "Changes in random training cohort, checkpoint and threshold mean that original old-test versus new-test scores "
        "alone cannot prove a sample-size effect. No expansion to 9,600 or test-informed retuning was performed.", "",
        "## Inference timing", "",
        "CPU two threads, eval/inference_mode; encoded tensors in memory; 10 warmups then 100 calls. "
        "Excludes Python import, checkpoint loading, JSON, validation and encoding. Reported per-example latency "
        "for batch 128 is amortized throughput latency, not independent request latency. No simulator speedup claim.", "",
        "| Architecture/seed | Batch-1 ms | Batch-128 total ms |", "|---|---:|---:|"]
    for name, row in evaluation["timings"].items():
        lines.append(f"| {name} | {row['1']['batch_ms']:.4f} | {row['128']['batch_ms']:.4f} |")
    lines += ["", "## Artifacts, service and reproduction", "",
        f"Load `{checkpoint_path}` with `app.ml.service.PredictionService`. `capabilities()`, "
        "`compatibility(grid, identity, definition, horizon=20)` and `predict(...)` are simulator-free. The service "
        "rejects unsupported horizon, size, state IDs/order or rules. Estimates are uncalibrated. "
        f"`app.ml.results.load_experiment_results('{results_path}')` reads dashboard data without a model or simulator. "
        "No FastAPI/React endpoints/components or exact Q1-Q5 algorithms were added.", "",
        "```powershell", "# From backend; destinations must be fresh. Commands refuse artifact overwrites.",
        "..\\.venv\\Scripts\\python.exe -B -m experiments.neural_networks.phase3_data",
        "..\\.venv\\Scripts\\python.exe -B -m experiments.neural_networks.phase3_train",
        "..\\.venv\\Scripts\\python.exe -B -m experiments.neural_networks.phase3_evaluate",
        "..\\.venv\\Scripts\\python.exe -B -m experiments.neural_networks.phase3_report",
        f"..\\.venv\\Scripts\\python.exe -B -m app.ml.predict {checkpoint_path} experiments/neural_networks/results/nn_seed42/demo_input.json",
        "```", "", "The scripts default to the fixed Phase 3 paths; for a second scientific experiment use a new versioned "
        "protocol/report/output location rather than deleting preserved results. Training can resume completed, hash-verified runs "
        "before selection exists. Evaluation is one-shot and records a pre-prediction marker. To reproduce in another checkout, "
        "retain the source/protocols and earlier historical data or regenerate Phase 1/2 before leakage auditing. "
        "Weights and raw NPZ files remain ignored locally; transfer the selected checkpoint, its metadata and pinned "
        "P2 requirements to the future GUI host. The saved model loads without retraining.", "",
        "## Limitations", "",
        "Only these known Life/Brain rules, 20x20 and N=20 were studied. Three seeds and finite test cohorts do not "
        "establish arbitrary-rule generalization. Class imbalance, seed variability, potentially missed motifs and "
        "uncalibrated probabilities remain. Model families differ in regularization/capacity as well as locality. "
        "D4 leakage auditing does not rule out all near-duplicates. Confidence intervals are exploratory; multiple "
        "architectures were evaluated once after validation selection, not independently replicated experiments. "
        "Keep negative findings and avoid interpreting a small lead or an interval crossing zero as decisive improvement.", ""]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    for axis, name in zip(axes.flat, protocol["architectures"]):
        for seed in protocol["training_seeds"]:
            training = json.loads((REPORT / "training" / name / str(seed) / "training.json").read_text())
            rows = training["history"]
            axis.plot([r["epoch"] for r in rows], [r["train_loss"] for r in rows], color="tab:blue", alpha=.55)
            axis.plot([r["epoch"] for r in rows], [r["validation_loss"] for r in rows], color="tab:orange", alpha=.55)
        axis.set(title=name, xlabel="Epoch", ylabel="BCE")
        axis.grid(alpha=.2)
    fig.suptitle("Phase 3: training (blue), validation (orange), three seeds each")
    fig.savefig(REPORT / "learning_curves.png", dpi=160)
    plt.close(fig)
    print(target)


if __name__ == "__main__":
    run()
