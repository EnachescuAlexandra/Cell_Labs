# P2 Phase 3 measured experiment

## Diagnosis and controls

Phase 2 showed measured overfitting (epoch-12 validation BCE .5501, epoch-24 .6102 while training BCE fell to .4065), strong class imbalance and Brain .10 recall 2/22. Its 56,545 parameters versus 840 training histories is a capacity/data concern, not proof of the cause. Max pooling can discard local arrangements; whether that matters is a hypothesis. State-order one-hot encoding and adjacent-frame labels remain appropriate. No P1 code or codecs were duplicated.

The shared Phase 2 trainer, P1 loader/generator, preprocessing, encoding, metrics and baselines were reused. The original architecture is unchanged. The compact family changes pooling, head size and regularization together, so the study does not isolate a causal pooling effect.

## Frozen protocol

Training seeds 42/123/2026; Adam .001 for original, AdamW .001/weight decay .001 for other models; dropout .2 in compact/hybrid/MLP heads. Batch 64, maximum 60 epochs, patience 12, CPU two threads. Unweighted BCE for all; no resampling. Checkpoints minimize validation BCE. One validation-selected threshold per architecture maximizes mean macro F1 across three seeds on the fixed .20:.05:.80 grid. Ties prefer .5 proximity, then the lower threshold. Architecture ties prefer fewer parameters then lexical name. Deployment seed is always 42. Baseline normalization/coefficients use training only; baseline thresholds use validation only. No confirmatory prediction preceded the frozen selection. All candidates share the same held-out examples.

Protocol SHA-256: `9828b68ce44f777c104c40417d4a723f59f60c7ee0ec57e36cee4e94c1ff8a53`. Selection SHA-256: `0335666c1c5212340d39a069c8030eaedffdfd7d9a132edae502c9ce3516d357`.

Reference evaluation was separately frozen before held-out predictions: the preserved Phase 2 checkpoint is evaluated on both new cohorts at .5, with original CNN also reported at .5 to distinguish threshold changes. Original Phase 2 results on its old test set (.7167 accuracy/.7848 binary F1) are not a controlled comparison.

## Dataset

5400 new independent histories, including 4,800 development (3,360/720/720) and 600 confirmatory-only. G0-G21, 20x20, N=20 inclusive fixed-point semantics. Generation/export 299.864 s; 140,460,411 bytes. No exact or D4-equivalent initials within/across sources/cohorts or against 1488 earlier initials. Native P1 split names in the confirmatory exports are provenance only: all 600 are test-only. No difficult examples were removed. D4 is valid for these square, isotropic fixed-boundary rules; translations are not boundary-preserving symmetries and were not treated as duplicates.

| Cohort | Automaton | Density | Native split | Positive | Negative |
|---|---|---:|---|---:|---:|
| development | life | 0.05 | train | 761 | 79 |
| development | life | 0.05 | validation | 164 | 16 |
| development | life | 0.05 | test | 170 | 10 |
| development | life | 0.1 | train | 465 | 375 |
| development | life | 0.1 | validation | 102 | 78 |
| development | life | 0.1 | test | 94 | 86 |
| development | brain | 0.05 | train | 601 | 239 |
| development | brain | 0.05 | validation | 135 | 45 |
| development | brain | 0.05 | test | 130 | 50 |
| development | brain | 0.1 | train | 331 | 509 |
| development | brain | 0.1 | validation | 72 | 108 |
| development | brain | 0.1 | test | 76 | 104 |
| confirmatory | life | 0.05 | train | 97 | 8 |
| confirmatory | life | 0.05 | validation | 20 | 3 |
| confirmatory | life | 0.05 | test | 19 | 3 |
| confirmatory | life | 0.1 | train | 45 | 60 |
| confirmatory | life | 0.1 | validation | 14 | 9 |
| confirmatory | life | 0.1 | test | 13 | 9 |
| confirmatory | brain | 0.05 | train | 73 | 32 |
| confirmatory | brain | 0.05 | validation | 16 | 7 |
| confirmatory | brain | 0.05 | test | 12 | 10 |
| confirmatory | brain | 0.1 | train | 50 | 55 |
| confirmatory | brain | 0.1 | validation | 9 | 14 |
| confirmatory | brain | 0.1 | test | 4 | 18 |

Dense P1 archives and float32 one-hot tensors are used in training. Sparse storage reduces bytes for mostly-zero grids but ordinary PyTorch Conv2d/Linear computation here is dense; P1 sparse/packed codecs are unchanged and are not specialized sparse neural-network operators.

## Architectures and validation selection

Original: unchanged Phase 2 3→16→32 convolutions/max-pools and 802→64→1 head. Compact: 3→12→16 3x3 convolutions before a single 5x5 average pool, then 258→32→1 dropout head. Hybrid: same compact spatial features plus three G0 state proportions, standardized using training-only moments, 261→32→1 head. MLP: flattened 1,200 one-hot grid entries plus identity, 1202→32→16→1 with dropout. The MLP lacks convolutional locality/weight sharing; it is a controlled candidate, not a universal test of MLP capability.

| Architecture | Parameters | Threshold | Validation macro F1 mean ± sample SD | Training seconds total |
|---|---:|---:|---:|---:|
| original | 56,545 | 0.60 | 0.7095 ± 0.0078 | 116.992 |
| compact | 10,401 | 0.60 | 0.7092 ± 0.0118 | 194.649 |
| hybrid | 10,497 | 0.60 | 0.7173 ± 0.0093 | 233.684 |
| mlp | 39,041 | 0.60 | 0.6853 ± 0.0025 | 26.771 |

Selected architecture: **hybrid**, fixed seed **42**. Selection is based on validation, not which seed/architecture wins the confirmatory comparison.

| Architecture | Seed | Best epoch | Training seconds | Validation macro F1 |
|---|---:|---:|---:|---:|
| original | 42 | 9 | 37.893 | 0.7166 |
| original | 123 | 14 | 45.850 | 0.7012 |
| original | 2026 | 12 | 33.249 | 0.7108 |
| compact | 42 | 58 | 77.992 | 0.7213 |
| compact | 123 | 20 | 40.665 | 0.6978 |
| compact | 2026 | 60 | 75.992 | 0.7083 |
| hybrid | 42 | 60 | 71.031 | 0.7078 |
| hybrid | 123 | 58 | 76.651 | 0.7178 |
| hybrid | 2026 | 60 | 86.001 | 0.7262 |
| mlp | 42 | 7 | 9.063 | 0.6826 |
| mlp | 123 | 8 | 8.841 | 0.6875 |
| mlp | 2026 | 7 | 8.867 | 0.6857 |

## development held-out results (n=720)

Values for NN rows are mean ± sample SD across training seeds. Baselines are deterministic (SD=0). Binary F1 is positive-class F1; macro F1 averages the two class F1 scores. Confusion matrices use true rows [0,1], predicted columns [0,1].

| Method | Accuracy | Precision | Recall | Binary F1 | Macro F1 | Balanced accuracy | Positive prediction rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| original | 0.7130 ± 0.0021 | 0.8266 ± 0.0077 | 0.7092 ± 0.0142 | 0.7633 ± 0.0049 | 0.6993 ± 0.0007 | 0.7146 ± 0.0034 | 0.5602 ± 0.0165 |
| compact | 0.7028 ± 0.0072 | 0.8169 ± 0.0048 | 0.7021 ± 0.0161 | 0.7551 ± 0.0085 | 0.6885 ± 0.0060 | 0.7031 ± 0.0048 | 0.5611 ± 0.0146 |
| hybrid | 0.7185 ± 0.0071 | 0.8332 ± 0.0103 | 0.7113 ± 0.0121 | 0.7674 ± 0.0065 | 0.7055 ± 0.0077 | 0.7217 ± 0.0090 | 0.5574 ± 0.0139 |
| mlp | 0.7023 ± 0.0040 | 0.7765 ± 0.0025 | 0.7638 ± 0.0129 | 0.7701 ± 0.0053 | 0.6739 ± 0.0017 | 0.6752 ± 0.0005 | 0.6421 ± 0.0129 |
| majority | 0.6528 | 0.6528 | 1.0000 | 0.7899 | 0.3950 | 0.5000 | 1.0000 |
| identity | 0.5806 | 0.7333 | 0.5617 | 0.6361 | 0.5705 | 0.5889 | 0.5000 |
| proportions | 0.7083 | 0.8457 | 0.6766 | 0.7518 | 0.6991 | 0.7223 | 0.5222 |
| preserved_phase2 | 0.7153 | 0.7801 | 0.7851 | 0.7826 | 0.6851 | 0.6846 | 0.6569 |

Per-seed, per-automaton and per-density full metrics, confusion matrices and support are in `evaluation.json`; selected seed-42 subgroups are shown below.

| Selected seed-42 group | Accuracy | Precision | Recall | Binary F1 | Macro F1 | TN/FP/FN/TP | Negative/positive support |
|---|---:|---:|---:|---:|---:|---|---|
| overall | 0.7167 | 0.8410 | 0.6979 | 0.7628 | 0.7055 | 188/62/142/328 | 250/470 |
| life | 0.7667 | 0.8913 | 0.7765 | 0.8300 | 0.7291 | 71/25/59/205 | 96/264 |
| brain | 0.6667 | 0.7688 | 0.5971 | 0.6721 | 0.6666 | 117/37/83/123 | 154/206 |
| life:0.05 | 0.9389 | 0.9441 | 0.9941 | 0.9685 | 0.4842 | 0/10/1/169 | 10/170 |
| life:0.1 | 0.5944 | 0.7059 | 0.3830 | 0.4966 | 0.5785 | 71/15/58/36 | 86/94 |
| brain:0.05 | 0.7389 | 0.7785 | 0.8923 | 0.8315 | 0.6256 | 17/33/14/116 | 50/130 |
| brain:0.1 | 0.5944 | 0.6364 | 0.0921 | 0.1609 | 0.4468 | 100/4/69/7 | 104/76 |

## confirmatory held-out results (n=600)

Values for NN rows are mean ± sample SD across training seeds. Baselines are deterministic (SD=0). Binary F1 is positive-class F1; macro F1 averages the two class F1 scores. Confusion matrices use true rows [0,1], predicted columns [0,1].

| Method | Accuracy | Precision | Recall | Binary F1 | Macro F1 | Balanced accuracy | Positive prediction rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| original | 0.6972 ± 0.0082 | 0.7934 ± 0.0186 | 0.6927 ± 0.0173 | 0.7393 ± 0.0061 | 0.6889 ± 0.0101 | 0.6987 ± 0.0133 | 0.5417 ± 0.0249 |
| compact | 0.7156 ± 0.0038 | 0.8070 ± 0.0066 | 0.7115 ± 0.0162 | 0.7561 ± 0.0065 | 0.7074 ± 0.0026 | 0.7168 ± 0.0022 | 0.5467 ± 0.0167 |
| hybrid | 0.7028 ± 0.0164 | 0.8042 ± 0.0081 | 0.6882 ± 0.0310 | 0.7414 ± 0.0188 | 0.6958 ± 0.0150 | 0.7074 ± 0.0127 | 0.5306 ± 0.0234 |
| mlp | 0.6844 ± 0.0084 | 0.7368 ± 0.0114 | 0.7643 ± 0.0109 | 0.7502 ± 0.0054 | 0.6608 ± 0.0111 | 0.6592 ± 0.0119 | 0.6433 ± 0.0167 |
| majority | 0.6200 | 0.6200 | 1.0000 | 0.7654 | 0.3827 | 0.5000 | 1.0000 |
| identity | 0.5733 | 0.6933 | 0.5591 | 0.6190 | 0.5671 | 0.5778 | 0.5000 |
| proportions | 0.6900 | 0.8059 | 0.6586 | 0.7249 | 0.6849 | 0.6999 | 0.5067 |
| preserved_phase2 | 0.6983 | 0.7442 | 0.7823 | 0.7628 | 0.6743 | 0.6718 | 0.6517 |

Per-seed, per-automaton and per-density full metrics, confusion matrices and support are in `evaluation.json`; selected seed-42 subgroups are shown below.

| Selected seed-42 group | Accuracy | Precision | Recall | Binary F1 | Macro F1 | TN/FP/FN/TP | Negative/positive support |
|---|---:|---:|---:|---:|---:|---|---|
| overall | 0.6950 | 0.8098 | 0.6640 | 0.7297 | 0.6899 | 170/58/125/247 | 228/372 |
| life | 0.7667 | 0.8594 | 0.7933 | 0.8250 | 0.7375 | 65/27/43/165 | 92/208 |
| brain | 0.6233 | 0.7257 | 0.5000 | 0.5921 | 0.6211 | 105/31/82/82 | 136/164 |
| life:0.05 | 0.9067 | 0.9122 | 0.9926 | 0.9507 | 0.5379 | 1/13/1/135 | 14/136 |
| life:0.1 | 0.6267 | 0.6818 | 0.4167 | 0.5172 | 0.6064 | 64/14/42/30 | 78/72 |
| brain:0.05 | 0.6600 | 0.7315 | 0.7822 | 0.7560 | 0.5978 | 20/29/22/79 | 49/101 |
| brain:0.1 | 0.5867 | 0.6000 | 0.0476 | 0.0882 | 0.4105 | 85/2/60/3 | 87/63 |

Paired bootstrap (selected seed 42 minus validation-selected baseline `proportions`), macro F1 difference 95% percentile interval: [-0.022266317821797547, 0.030691188162519797]. This quantifies example-sampling uncertainty conditional on this training run; it does not include full training-set/seed uncertainty.

## Spatial diagnostic and interpretation

Shuffling uses validation only, fixed RNG 31415, preserving G0 state counts and identity. Scores after shuffling are against ORIGINAL labels: they diagnose broken input/label correspondence, not the actual phenomenon label of the altered initial condition. Changes in probability alone do not prove useful spatial prediction. The proportion baseline is exactly invariant to this operation.

| Architecture | Original validation macro F1 | Shuffled/original-label macro F1 | Mean absolute probability change |
|---|---:|---:|---:|
| original | 0.7095 | 0.6779 | 0.0810 |
| compact | 0.7092 | 0.6791 | 0.0659 |
| hybrid | 0.7173 | 0.6737 | 0.0985 |
| mlp | 0.6853 | 0.6843 | 0.0703 |

Use confirmatory NN/baseline comparisons on identical inputs, not shuffle sensitivity alone, when assessing spatial value. The original model's expanded-data results can be compared on the same fresh cohort with the preserved Phase 2 model. The evaluation JSON also stores every new model's fixed-.5 metrics. Changes in random training cohort, checkpoint and threshold mean that original old-test versus new-test scores alone cannot prove a sample-size effect. No expansion to 9,600 or test-informed retuning was performed.

## Inference timing

CPU two threads, eval/inference_mode; encoded tensors in memory; 10 warmups then 100 calls. Excludes Python import, checkpoint loading, JSON, validation and encoding. Reported per-example latency for batch 128 is amortized throughput latency, not independent request latency. No simulator speedup claim.

| Architecture/seed | Batch-1 ms | Batch-128 total ms |
|---|---:|---:|
| original:42 | 0.9697 | 8.2254 |
| original:123 | 0.8558 | 10.0228 |
| original:2026 | 0.6803 | 8.5558 |
| compact:42 | 0.5325 | 7.7985 |
| compact:123 | 0.4144 | 5.2962 |
| compact:2026 | 0.5089 | 8.9318 |
| hybrid:42 | 1.0552 | 7.1294 |
| hybrid:123 | 1.1096 | 8.3006 |
| hybrid:2026 | 0.9889 | 7.6250 |
| mlp:42 | 0.1272 | 0.5498 |
| mlp:123 | 0.1338 | 0.5574 |
| mlp:2026 | 0.1333 | 0.6279 |

## Artifacts, service and reproduction

Load `p2/runs/phase3/selected/model.pt` with `app.ml.service.PredictionService`. `capabilities()`, `compatibility(grid, identity, definition, horizon=20)` and `predict(...)` are simulator-free. The service rejects unsupported horizon, size, state IDs/order or rules. Estimates are uncalibrated. `app.ml.results.load_experiment_results('p2/results/phase3')` reads dashboard data without a model or simulator. No FastAPI/React endpoints/components or exact Q1-Q5 algorithms were added.

```powershell
# From backend; destinations must be fresh. Commands refuse artifact overwrites.
..\.venv\Scripts\python.exe -B -m p2.phase3_data
..\.venv\Scripts\python.exe -B -m p2.phase3_train
..\.venv\Scripts\python.exe -B -m p2.phase3_evaluate
..\.venv\Scripts\python.exe -B -m p2.phase3_report
..\.venv\Scripts\python.exe -B -m app.ml.predict p2/runs/phase3/selected/model.pt p2/results/nn_seed42/demo_input.json
```

The scripts default to the fixed Phase 3 paths; for a second scientific experiment use a new versioned protocol/report/output location rather than deleting preserved results. Training can resume completed, hash-verified runs before selection exists. Evaluation is one-shot and records a pre-prediction marker. To reproduce in another checkout, retain the source/protocols and earlier historical data or regenerate Phase 1/2 before leakage auditing. Weights and raw NPZ files remain ignored locally; transfer the selected checkpoint, its metadata and pinned P2 requirements to the future GUI host. The saved model loads without retraining.

## Limitations

Only these known Life/Brain rules, 20x20 and N=20 were studied. Three seeds and finite test cohorts do not establish arbitrary-rule generalization. Class imbalance, seed variability, potentially missed motifs and uncalibrated probabilities remain. Model families differ in regularization/capacity as well as locality. D4 leakage auditing does not rule out all near-duplicates. Confidence intervals are exploratory; multiple architectures were evaluated once after validation selection, not independently replicated experiments. Keep negative findings and avoid interpreting a small lead or an interval crossing zero as decisive improvement.
