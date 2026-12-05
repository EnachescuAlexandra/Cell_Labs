# P2: predicting fixed-point stabilization from G0

## Phase 4 ? Neural Network GUI (current application)

The existing FastAPI/React application now includes **Neural Network** and
**Experimental results** views. No retraining was performed. The frozen hybrid
CNN has 10,497 parameters, seed 42, threshold .60, known Life/Brain rules,
20?20 grids and inclusive N=20 fixed-point prediction. See the
[Phase 4 integration report](results/phase4/REPORT.md),
[live browser evidence](results/phase4/browser.json),
[prediction screenshot](results/phase4/life-incorrect.png), and
[dashboard screenshot](results/phase4/experimental-dashboard.png).

From the repository root, prepare a clean Python environment if necessary:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
```

Obtain the selected 51,621-byte `model.pt` from the team. No dataset archives or
training runs are required. From `backend`, install it using:

```powershell
..\.venv\Scripts\python.exe -m experiments.neural_networks.install_model C:\path\to\model.pt
```

For this workspace the source is `experiments/neural_networks/runs/phase3/selected/model.pt`. The installer
checks the SHA-256 recorded in Phase 3 and copies it into ignored
`artifacts/ml/phase3-selected/model.pt`. Optionally set `CELLLAB_ML_CHECKPOINT`
to the verified file. The API checks its digest too. The version is
`celllab.p2.nn.v3`. Without weights or Torch, normal simulation, saved results,
initial-grid generation and exact verification remain usable; prediction is
explicitly unavailable. Restart after installing optional dependencies.

Launch backend from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open http://127.0.0.1:5173 and choose **Neural Network**. Select an automaton,
paint cells using the actual state legend, generate seeded random G0 with the
P1 generator, load a curated example, or reuse a compatible simulator initial
configuration. Reuse validates the full rules; the normal built-ins can have
unsupported grid dimensions. Custom 20?20 definitions must exactly match the
trained definitions. Other automata remain available in Simulation.

Choose **Predict with Neural Network**. This action receives only G0/identity
and does not simulate. The probability is an uncalibrated model estimate, not
confidence or an empirical guarantee; classify positive at probability ? .60.
Then explicitly choose **Verify with Simulator** for the same G0. This separate
operation computes through G21, reports the first t in 0?20 with G(t)=G(t+1),
and shows the stable grid. A negative means no fixed point by N=20, not never.
Editing G0 or changing automaton invalidates displayed and pending results.

For a short demonstration, load Life's correct positive, correct negative and
incorrect examples, then repeat for Brain. Predictions are computed at runtime;
no outputs are embedded in the examples file. These six inputs were curated for
outcome coverage, not unbiased evaluation. Life/Brain false positives have
measured probabilities .769660/.625247 while exact simulation finds no fixed
point by N=20. Correct positives stabilize at t=5/t=3.

Open **Experimental results** for the saved Phase 2/3 study. Labels distinguish
validation, development test, confirmatory, seed 42 and three-seed means.
Selected confirmatory accuracy is 69.50%; the proportion baseline achieves
69.00%, and the paired interval does not establish a reliable CNN advantage.
Brain activity .10 positive recall is only 4.76%. The dashboard includes support,
confusion matrix, per-automaton/density metrics, four architectures, all
baselines, class counts, saved curves and timing caveats.

No P3/Q2 service exists in this checkout. The isolated P2 verification adapter
reuses the existing runner and P2 labels; agree on these semantics with P3 before
replacing it. No simulation engine, P1 or compression implementation was changed.

Tests (from `backend`):

```powershell
..\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.test-tmp/phase4-full
```

From `frontend`: `npm.cmd test` and `npm.cmd run build`. Optional browser checks
use installed Edge and test-only Playwright: from root,
`.venv/Scripts/python.exe -m pip install playwright`, then with both servers
running `.venv/Scripts/python.exe backend/experiments/neural_networks/browser_check.py`. Screenshots and
live observations are in `experiments/neural_networks/results/phase4`. No frontend lint script is configured.

The original checkpoint and all previous experiment artifacts are hash-checked
against `results/phase4/preserved_artifacts.json`. No model was retrained, no
selection changed, and no files were committed or pushed. Recommended future
checkpoint distribution is a small versioned team/release asset with its
SHA-256; no upload or release was created here.

---

## Phase 3 — controlled performance study

Phase 1 and Phase 2 below remain historical references. Phase 3 uses the same
two known automata, 20x20 grids, dense three-channel G0 encoding and inclusive
N=20 fixed-point labels requiring G21. No future frame or stabilization time is
an inference feature. The professor's initial-condition prediction experiment
is retained; no P3 questions, RL, new automata, API or React work is included.

The full measured study is in [Phase 3 REPORT.md](../../../docs/experiments/neural_networks/phase3/REPORT.md), with
machine-readable [selection](results/phase3/selection.json),
[evaluation](results/phase3/evaluation.json) and
[dashboard data](results/phase3/dashboard.json). Phase 2 checkpoints and 32
earlier report/config/weight artifacts were hash-snapshotted before this phase.
They remain unchanged. Core reusable P2 modules were extended compatibly.

**Measured outcome:** validation selected the **hybrid CNN**, threshold **.60**,
deployment seed **42**. Its confirmatory macro F1 across three training seeds is
**.6958 ± .0150**, versus **.6849** for the validation-selected proportion baseline.
The deployed seed-42 checkpoint has macro F1 **.6899**, accuracy **.6950**,
precision **.8098**, recall **.6640**, binary F1 **.7297**, balanced accuracy
**.7048**, and positive prediction rate **.5083**. Its confusion matrix is
`[[170,58],[125,247]]`, support 228 negative / 372 positive.

| Candidate | Parameters | Validation macro F1 mean | Confirmatory accuracy mean ± SD | Confirmatory macro F1 mean ± SD |
|---|---:|---:|---:|---:|
| Original CNN, expanded data | 56,545 | .7095 | .6972 ± .0082 | .6889 ± .0101 |
| Compact CNN | 10,401 | .7092 | .7156 ± .0038 | .7074 ± .0026 |
| Hybrid CNN (selected) | 10,497 | .7173 | .7028 ± .0164 | .6958 ± .0150 |
| Compact MLP | 39,041 | .6853 | .6844 ± .0084 | .6608 ± .0111 |

The compact model's higher confirmatory score did **not** change the frozen
selection. Confirmatory baselines: majority accuracy .6200/macro F1 .3827;
identity .5733/.5671; proportions .6900/.6849. The preserved Phase 2 checkpoint
on these same fresh examples gives .6983/.6743. At fixed .5 the expanded original
CNN seed 42 gives .7217/.7044; this helps distinguish threshold effects, but random
training-cohort changes still prevent a pure causal sample-size claim.

The selected seed-42 minus proportion-baseline macro-F1 difference has a paired
95% bootstrap interval **[-.0223, .0307]**. A reliable advantage beyond state
statistics has **not** been established. Validation spatial shuffling reduces
hybrid macro F1 from .7173 to .6737, indicating use of spatial correspondence;
this is not sufficient proof of out-of-sample spatial benefit. The MLP's shuffle
score is essentially unchanged (.6853 to .6843).

The deployed model's confirmatory Life accuracy/macro F1 are .7667/.7375; Brain
.6233/.6211. Brain .10 recall is only **3/63 (.0476)**, so it remains unsuitable
for reliable positive detection in that subgroup. High Life .05 accuracy again
conceals weak negative detection. Keep this model as the validation-selected
experimental NN for future GUI work, not as a guaranteed phenomenon detector.

Total recorded training-loop time for 12 runs was **572.096 s** (wall time, some
tests ran concurrently). Selected-model warm CPU inference was **1.055 ms** per
batch-1 call and **7.129 ms** per batch-128 call, excluding import/load/validation/
encoding; see full timing conditions in the report. Some hybrid/compact runs
reached the epoch cap; these are bounded experiments, not optimized architectures.

Phase 2 diagnosis: measured training/validation divergence indicates overfitting;
its Brain .10 recall was 2/22 and its proportion baseline beat the CNN. Too few
independent examples for its capacity and loss of local details under pooling
are hypotheses, not established causes. Phase 3 compares the unchanged original
CNN with compact CNN, proportion-augmented CNN and compact MLP on identical data.

### Expanded data and experimental controls

Generated **4,800 development trajectories** (3,360 train / 720 validation / 720
held-out test) plus **600 independent confirmatory-only trajectories**. Each of
the four automaton/density groups has 1,200 development and 150 confirmatory
histories. Fresh seeds, full definitions/hashes, state maps and P1 archives are
preserved. Generation/export cost **299.864 seconds** and **140,460,411 bytes**.
All 5,400 initial configurations were checked for exact and D4 symmetry duplicates
within/across cohorts and against all 1,488 earlier pilot/Phase 2 grids: none.
Translations are not symmetries of these fixed boundaries and were not collapsed.

| Group | Train positive/negative | Validation positive/negative | Development test positive/negative | Confirmatory positive/negative |
|---|---:|---:|---:|---:|
| Life .05 | 761/79 | 164/16 | 170/10 | 136/14 |
| Life .10 | 465/375 | 102/78 | 94/86 | 72/78 |
| Brain .05 | 601/239 | 135/45 | 130/50 | 101/49 |
| Brain .10 | 331/509 | 72/108 | 76/104 | 63/87 |

These counts were reported before training. No difficult examples were removed,
no class weights/resampling were applied, and no expansion to 9,600 was made.
The confirmatory archives retain native P1 split IDs for provenance, but **all
600 histories are evaluation-only**, including those whose native split is named
train/validation. The adapter rejects confirmatory-role manifests by default;
evaluation must explicitly opt in.

The frozen protocol uses seeds **42, 123, 2026**, maximum 60 epochs, patience 12,
batch 64, learning rate .001 and CPU/two threads. Original CNN uses unchanged
Adam/no regularization. Other candidates use AdamW, decay .001 and head dropout
.2. Standard BCE is used across candidates to keep the comparison controlled;
majority-positive prevalence alone was not treated as sufficient justification
for a class-weight search. Validation-selected thresholds address decision costs.

Checkpoints minimize validation BCE. One threshold per architecture maximizes
mean validation macro F1 across the three seeds on the fixed .20:.05:.80 grid.
Architecture selection uses that mean; ties prefer fewer parameters then name.
Threshold ties prefer proximity to .5 then lower. Deployment always uses seed 42,
not the best test seed. Baseline fits/normalization use training only; baseline
thresholds use validation only. Selection and checkpoint hashes are frozen before
any model predictions on either held-out cohort. Evaluation is one-shot.

The original has 56,545 parameters; compact CNN 10,401; hybrid 10,497; MLP 39,041.
Compact convolutions run twice at full resolution before a single average pool
and small head. Hybrid adds training-standardized G0 state proportions. The MLP
uses flattened one-hot grids and identity without convolutional weight sharing.
Pooling, capacity and regularization change together, so no isolated causal
pooling effect can be claimed. Per-seed metrics and learning curves are retained.

A predeclared validation-only cell-shuffle diagnostic preserves state proportions
and breaks spatial correspondence with original labels. It measures sensitivity
and original-label score change, not the true label of the shuffled simulation.
The proportion baseline is invariant. Useful spatial prediction requires a
comparison against the statistical baseline on identical untouched examples.

Sparse **storage** and dense neural-network **computation** are distinct: P1's
existing sparse/packed codecs remain available unchanged, while these ordinary
Conv2d/Linear models use dense float32 tensors. No sparse NN operators or duplicate
codecs were added. There are no runtime conversational-agent/external-AI calls.

### Reproduction and future GUI service

No additional dependencies beyond Phase 2 are needed. From `backend`:

```powershell
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_data
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_train
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_evaluate
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_report
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_verify
..\.venv\Scripts\python.exe -B -m app.ml.predict experiments/neural_networks/runs/phase3/selected/model.pt experiments/neural_networks/results/nn_seed42/demo_input.json
```

The frozen configuration is in `phase3_protocol.json`, with separate diagnostic
and pre-held-out reference-evaluation protocols. To reproduce without overwriting
anything, set `$env:CELLLAB_P2_RUN = 'phase3-reproduction'` before running the five
Phase 3 commands above. This selects separate `experiments/neural_networks/output/phase3-reproduction`,
`experiments/neural_networks/runs/phase3-reproduction` and `experiments/neural_networks/results/phase3-reproduction` directories.
Use the corresponding checkpoint path for prediction. Clear the variable with
`Remove-Item Env:CELLLAB_P2_RUN` to return to the original experiment. In another
checkout, regenerate the earlier Phase 1/2 raw datasets for historical leakage
checks first; reports alone cannot reconstruct symmetry checks. Scripts refuse to replace existing experimental
artifacts. Training can reuse completed hash-verified runs before selection exists.
The reference Phase 2 checkpoint is additionally evaluated on the same fresh
cohorts at .5; new models also have fixed-.5 metrics. Comparing only the old
Phase 2 test score with a new test score would be uncontrolled.

```python
from app.ml.service import PredictionService
from app.ml.results import load_experiment_results

service = PredictionService('experiments/neural_networks/runs/phase3/selected/model.pt')
capabilities = service.capabilities()
# Numeric state-ID G0 and the complete 20x20 definition:
# status = service.compatibility(grid, 'life', definition, horizon=20)
# prediction = service.predict(grid, 'life', definition, horizon=20)
dashboard = load_experiment_results('experiments/neural_networks/results/phase3')
```

The service provides supported identities, dimensions, N, version, compatibility,
label, probability and threshold. Estimates are uncalibrated probabilities, not
guaranteed confidence. Unsupported sizes, mappings, rules and horizons are rejected.
The old Predictor/Phase 2 checkpoint interface remains supported. All four new
architecture loaders are tested in a fresh process with simulator/offline imports
blocked. Transfer the selected checkpoint, its metadata and pinned P2 requirements
to the eventual GUI host; no retraining or undocumented local data dependency is
needed for prediction. Verification with exact simulation remains a separate
operation. No FastAPI endpoints or React components were implemented.

Actual checks (from `backend`):

```powershell
..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/phase3-new -q tests/test_ml_phase3.py
# 11 passed in 30.02s.
..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/phase3-ml -q tests/test_ml_preprocessing.py tests/test_ml_experiment.py tests/test_ml_phase3.py
# 35 passed in 34.88s.
..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/phase3-p1 -q tests/test_p1_representation.py tests/test_p1_datasets.py tests/test_p1_l11.py
# 86 passed in 9.48s.
..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/phase3-final-full -q
# 228 passed in 48.39s, after the explicit confirmatory-role guard was added.
```

An earlier complete run also passed 228 tests in 48.77s; the initial compatibility
check passed 24 tests in 26.78s. No test failures occurred. `pip check` reported no
broken requirements and `git diff --check` passed. A nonessential CIM CPU-brand
query was denied; timing environment records the available processor identifier
and logical CPU count instead, without inferring an exact CPU brand. AI request
capture and factual session history are recorded in `docs/AI_Interactions.md`;
the complete original conversation export remains unavailable.

After adding the non-overwriting reproduction namespace and its regression test,
`tests/test_ml_phase3.py` passed **12 tests in 23.17s** using
`--basetemp=.test-tmp/phase3-run-names`. The final complete backend check was:

```powershell
..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/phase3-final-verified -q
# 229 passed in 59.07s, including all 36 current ML cases.
```

`phase3_verify` additionally rechecked every saved label/seed/split/count, all
exact/D4 leakage keys, the 32 earlier artifact hashes, 16 full simulator replays,
and the real selected-model service with offline imports actively blocked. See
`results/phase3/verification.json` and `checks.json`. Reproduction path resolution
and the historical-grid audit were smoke-tested with `CELLLAB_P2_RUN` set, without
regenerating or evaluating a second scientific cohort.

## Phase 2 — completed experiment, 2026-12-05

The scientific question is whether a small neural network can predict a future
fixed point from initial conditions, without running the cellular automaton at
inference time. Ground truth is derived offline from P1 trajectories using the
Phase 1 preprocessing function. It is not obtained from P3/Q2. The model sees
only G0 and an automaton identity vector. Fixed N=20 is stored in the checkpoint.
Rules are supplied to inference only for compatibility validation, not as a
learned rule representation. Claims apply to these two known rule definitions.

**Result:** the experiment executes reproducibly, but the CNN does not beat the
initial-state-proportion baseline. No model or threshold was tuned on test data.
The Phase 1 history below is retained as a historical report, not current status.

### Final dataset

`experiments.neural_networks.build_dataset` calls P1 `export_dataset` and `load_dataset`, then Phase 1
`preprocess_dataset`. It generates four sources of 300 trajectories each, 20x20,
21 simulated steps, preserving G0-G21. Density means P(ALIVE) for Life; activity
means P(FIRING or DYING) for Brain, split equally between these states.

| Source | Master seed | Training + / - | Validation + / - | Test + / - |
|---|---:|---:|---:|---:|
| Life .05 | 20300101 | 197 / 13 | 40 / 5 | 44 / 1 |
| Life .10 | 20300102 | 103 / 107 | 24 / 21 | 22 / 23 |
| Brain .05 | 20300201 | 145 / 65 | 35 / 10 | 34 / 11 |
| Brain .10 | 20300202 | 104 / 106 | 20 / 25 | 22 / 23 |
| Total | | **549 / 291** | **119 / 61** | **122 / 58** |

There are **1,200 independent trajectories**, split **840/180/180**. Each source
has 210/45/45 histories. The strong Life .05 imbalance was reported before
training and retained, rather than deleting examples or changing final test
membership. One negative test example in this subgroup cannot support reliable
claims about its negative-class performance.

Generation/export took **56.623 s**, storing **31,227,646 bytes** (~29.78 MiB)
across the complete P1 exports, excluding reports and installed dependencies.
The frame payload is 10,560,000 bytes; P1 also materializes transition pairs.
All 1,200 labels/seeds/splits and grouped counts were rechecked against loaded
archives. All 1,200 numeric initial grids are unique even without identity;
none matches any of the 288 pilot initial grids. Eight histories (IDs 0 and 299
of each source) were replayed and matched exactly. The other histories were not
resimulated. Symmetry-equivalent and near-duplicate grids were not checked.
See `results/final/{manifest.json,counts.csv,trajectories.json,audit.json}`.

The simulator revision is `88447e068e0f051ff8314588bec35d4cd9c7d970` and P1 code
remains unchanged. Source archive hashes preserve frames and split membership.
Seeds alone are insufficient to reproduce exports with a different simulator.

### Model and training

Encoding uses the declared mapping: Life DEAD/ALIVE in channels 0/1, channel 2
always zero; Brain OFF/FIRING/DYING in channels 0/1/2. Grids become float32
`[B,3,20,20]`; identity is `[B,2]` in the order Life, Brain.

```text
Conv2d(3,16,3,padding=1) -> ReLU -> MaxPool2d(2)
Conv2d(16,32,3,padding=1) -> ReLU -> MaxPool2d(2)
Flatten(800) + identity(2) -> Linear(802,64) -> ReLU -> Linear(64,1)
```

There are **56,545 trainable parameters**, one output logit, and an unweighted
`BCEWithLogitsLoss`. The classification threshold is fixed at .5 for every method.
Configuration: seed 42, Adam, learning rate .001, batch 64, maximum 60 epochs,
patience 12, CPU with two Torch threads and deterministic algorithms enabled.
No augmentation, resampling, class weighting or test-based tuning was used.

Training took **9.516 s** (training/validation loop including checkpoint writes,
excluding interpreter imports, data loading, baseline fitting and evaluation).
Early stopping completed **24 epochs** and selected **epoch 12** by minimum
validation BCE. At epoch 12: training BCE **.525569**, validation BCE **.550097**,
validation accuracy **.705556**. By epoch 24, training BCE fell to .406527 while
validation BCE rose to .610178, indicating overfitting. The epoch-12 checkpoint,
not the last model, was evaluated. A complete same-configuration CPU replay and
the automated small-run reproducibility test are recorded with the results.

![Measured training and validation learning curves](results/nn_seed42/learning_curves.png)

Training history, learning-curve CSV, baseline coefficients and environment
versions are retained under `results/nn_seed42/`. The actual local checkpoint is
`runs/seed42/model.pt` (231,089 bytes), SHA-256
`2e1f98f68746bc6ee03761e114fea9ce342a8be7c4f87ec6a724b4d1ac15c51d`.
Raw data and weight runs are ignored by Git; preserve them separately or rerun
the documented commands before distributing the demo. No commit/push occurred.

### Measured held-out evaluation

The test set was evaluated after checkpoint selection. All baselines were fitted
only on the 840 training examples. The majority baseline predicts the training
majority; the identity baseline estimates a positive rate per automaton. Both
produce all-positive labels at the fixed threshold in this cohort. The proportion
baseline is L2-regularized logistic regression using three **observed G0 state
fractions** plus identity. Feature normalization is fitted on training data only;
requested generation density and evaluation labels are not input features.
Newton optimization is implemented with NumPy, avoiding scikit-learn.

| Model | Accuracy | Precision | Recall | F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---|
| CNN | .7167 | .8087 | .7623 | .7848 | 36 / 22 / 29 / 93 |
| Majority | .6778 | .6778 | 1.0000 | .8079 | 0 / 58 / 0 / 122 |
| Identity only | .6778 | .6778 | 1.0000 | .8079 | 0 / 58 / 0 / 122 |
| Initial proportions | **.7611** | .7883 | .8852 | **.8340** | 29 / 29 / 14 / 108 |

Positive-class F1 alone can reward an all-positive classifier under imbalance:
CNN accuracy improves over majority, while its F1 is lower. The strongest
baseline exceeds the CNN on both overall accuracy and F1.

| Model / automaton | Accuracy | Precision | Recall | F1 | Negative / positive support |
|---|---:|---:|---:|---:|---|
| CNN / Life | .8111 | .8657 | .8788 | .8722 | 24 / 66 |
| CNN / Brain | .6222 | .7292 | .6250 | .6731 | 34 / 56 |
| Majority or identity / Life | .7333 | .7333 | 1.0000 | .8462 | 24 / 66 |
| Majority or identity / Brain | .6222 | .6222 | 1.0000 | .7671 | 34 / 56 |
| Proportions / Life | .8111 | .8769 | .8636 | .8702 | 24 / 66 |
| Proportions / Brain | .7111 | .7083 | .9107 | .7969 | 34 / 56 |

CNN confusion matrices, rows true [0,1], columns predicted [0,1]:
overall `[[36,22],[29,93]]`, Life `[[15,9],[8,58]]`, Brain `[[21,13],[21,35]]`.
Metrics use zero when a precision/recall/F1 denominator is zero. Every prediction
and every model's overall/automaton/density metrics and support are retained in
`results/nn_seed42/evaluation.json`.

| CNN subgroup | Accuracy | Precision | Recall | F1 | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---|
| Life .05 | .9778 | .9778 | 1.0000 | .9888 | 0 / 1 / 0 / 44 |
| Life .10 | .6444 | .6364 | .6364 | .6364 | 15 / 8 / 8 / 14 |
| Brain .05 | .7333 | .7500 | .9706 | .8462 | 0 / 11 / 1 / 33 |
| Brain .10 | .5111 | .5000 | .0909 | .1538 | 21 / 2 / 20 / 2 |

The weak Brain .10 recall is a major limitation: only 2 of 22 positives are
recognized. The very high Life .05 accuracy mostly reflects its imbalance; the
CNN misses its only negative. There are 51 total CNN errors (22 false positives,
29 false negatives). An explicit failure example is `life_q0.05:210`: predicted
positive with probability .885022, but saved-history label is 0. Another first
recorded Brain error is `brain_q0.05:9`, probability .725837, true label 0.
Probabilities are sigmoid estimates and have not been calibrated.

### Installation, reproduction and demo

Use the existing project environment. PyTorch was obtained from its official CPU
index, following the [official installation guide](https://pytorch.org/get-started/locally/).
The first sandboxed download failed with WinError 10013; an approved network retry
succeeded. No application changes were needed. Matplotlib is optional and used
only to export the standalone learning-curve plot. Core P1 requirements remain
unchanged. Actual versions: Python 3.14.10, NumPy 2.5.4, Torch 2.15.0+cpu,
Matplotlib 3.11.2. Exact installed package versions are in `environment.json`.

From repository root, equivalent pinned installation commands (the initial
successful installs used unpinned package names and the versions above):

```powershell
.\.venv\Scripts\python.exe -B -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -B -m pip install -r backend/experiments/neural_networks/requirements-plots.txt
.\.venv\Scripts\python.exe -B -m pip check
```

From `backend`, the following commands were executed:

```powershell
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.build_dataset
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.build_dataset --audit-only

..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/p2-phase2 -q tests/test_ml_experiment.py tests/test_ml_preprocessing.py
# 24 passed in 31.26s.

..\.venv\Scripts\python.exe -B -m app.ml.train --seed 42 --learning-rate 0.001 --batch-size 64 --epochs 60 --patience 12 --threads 2 --device cpu
..\.venv\Scripts\python.exe -B -m app.ml.evaluate
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.plot_learning

..\.venv\Scripts\python.exe -B -m experiments.neural_networks.demo --export-input experiments/neural_networks/results/nn_seed42/demo_input.json
..\.venv\Scripts\python.exe -B -m app.ml.predict experiments/neural_networks/runs/seed42/model.pt experiments/neural_networks/results/nn_seed42/demo_input.json
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.demo --source experiments/neural_networks/output/final/life_q0.05 --automaton life --trajectory 210

..\.venv\Scripts\python.exe -B -m app.ml.train --seed 42 --learning-rate 0.001 --batch-size 64 --epochs 60 --patience 12 --threads 2 --device cpu --output experiments/neural_networks/runs/seed42-reproduction

..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/p2-phase2-full -q
# 217 passed in 36.07s.
```

Generation and training refuse existing destinations. To reproduce locally while
preserving current results, use new `--output`/`--report` paths for generation,
`--data`/`--manifest`/`--output` for training, and corresponding `--run`/`--data`/
`--manifest`/`--output` arguments for evaluation. `--device auto` selects CUDA when
available; CPU was the only measured device. GPU determinism/performance was not
verified, and some deterministic CUDA operations may require extra configuration.

The default demo uses the first test ID of Brain .10, not a selection for success.
Actual example: ID 70, predicted 0, probability .446478, saved-history label 0,
correct. The separate explicit Life failure demo returns predicted 1 versus true 0.
`app.ml.predict` reads only a JSON G0, identity and full definition for validation;
it imports neither engine nor archive/preprocessing modules. A fresh-process test
actively blocks all those imports. `experiments.neural_networks.demo` separately loads a saved history to
show ground truth; this offline verification is outside the predictor.

Tests cover state encoding, invalid states, tensor dimensions and backward pass,
deterministic training, validation-loss selection, checkpoint round-trip, rule
and state-map rejection, inference import independence, baseline feature/label
independence and confusion ordering. Existing full backend tests passed. `pip
check` and `git diff --check` passed. No P1, engine, API, React, P3 or P4 files were
modified. Phase 1 working-tree changes were preserved. No commit or push occurred.

### Limitations and next decisions

This is one seeded model on one modest dataset. It provides no evidence that the
CNN outperforms simple G0 statistics or generalizes to other rules, grid sizes,
horizons, boundary conditions or initial-pattern distributions. Early validation
overfitting and Brain .10 failures suggest that spatial signal is not being used
effectively by this configuration. There are no confidence intervals, probability
calibration, speed comparison with exact simulation, or multi-seed performance
estimates. Import/startup time can exceed model compute time for this small task.

Keep this run as the honest baseline experiment. Further model selection should
use training/validation data only; use a fresh final test cohort for confirmatory
claims after decisions informed by these observed errors. Useful next studies are
multiple training seeds, within-density evaluation, and simple spatial features
versus the proportion baseline before adding CNN complexity. Do not silently
change the task or remove hard cases to improve scores. Modules separate the
target, encoding, model, training and inference, but unsupported extensions are
explicitly rejected rather than advertised as implemented. P1 coordination is
limited to freezing rule definitions/revision and agreeing artifact ownership;
no P1 code changes or P3/Q2 dependency are required.

## Phase 1: fixed-point prediction suitability (historical)

Implemented on `feature/nn-experiment`, 2026-12-05. No NN, dependency installation,
commit or push was performed. P1 generation, archive, mapping and simulator code
are reused unchanged. API, frontend and other contributions were not modified.

## Target and preprocessing contract

`app.ml.preprocessing.stabilization_labels(frames, N)` accepts an integer array
`[trajectory,time,row,column]` and returns `uint8 [trajectory]`. A label is 1 iff
there is an integer `0 <= t <= N` with `G(t) == G(t+1)` over the entire grid.
It requires at least N+2 frames, including G(N+1), even if earlier equality is
visible. N=0 is supported. Periodic return to an earlier, nonadjacent frame is
not a fixed point. Histories are assumed to come from P1's deterministic engine;
this comparison function does not validate the simulator rules or replay data.

`preprocess_dataset(ds, horizons)` adapts a verified P1 `Dataset`, returning one
`PhenomenonSubset` per original split. It never resplits or mutates source data.
Rows are trajectory-major, then horizon order, and contain:

| Field | Type/shape |
|---|---|
| initial_grids | source unsigned dtype `[examples,H,W]` |
| labels | uint8 `[examples]` |
| horizons | int64 `[examples]` |
| trajectory_ids | source int64 `[examples]` |
| seeds | source uint64 `[examples]` |

Keep `ds.metadata` with these rows: automaton definition, state mapping,
dimensions, archive SHA-256, master seed, distribution and version information.
A global source key is `(archive_sha256, trajectory_id)`, not trajectory ID or seed
alone. Automaton names alone do not identify modified rules. All horizons and
future augmentations of one initial grid must stay in the same split.

Example, from `backend`, after generating a pilot:

```python
from app.datasets.archive import load_dataset
from app.ml.preprocessing import preprocess_dataset

ds = load_dataset('experiments/neural_networks/output/primary/life_mixed')
train = preprocess_dataset(ds, [5, 10, 20])['train']
assert train.initial_grids.shape == (150, 20, 20)
```

## Actual checks and commands

Used the existing Windows `.venv` and its installed NumPy 2.5.4 / Python 3.14.10
(the exact pilot environment is recorded in each `results/*/run.json`). No pip
commands were run. Commands below were executed from `backend`:

```powershell
..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp-p2-p1 -q tests/test_p1_representation.py tests/test_p1_datasets.py tests/test_p1_l11.py
# 86 passed in 14.94s; no failures before implementation.

..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/p2 -q tests/test_ml_preprocessing.py
# 12 passed in 1.73s.

..\.venv\Scripts\python.exe -B -m experiments.neural_networks.pilot --benchmark-only
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.pilot
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.pilot --benchmark-only --automata brain
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.pilot --automata brain --output experiments/neural_networks/output/brain --report experiments/neural_networks/results/brain
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.pilot --automata brain --activities 0.02 0.05 0.1 --seed-offset 10000 --output experiments/neural_networks/output/brain_sparse --report experiments/neural_networks/results/brain_sparse
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.summarize
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.summarize --verify-sources

..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp/p2-full -q
# 205 passed in 16.76s.
```

P1's tests also execute their existing generator/fixture subprocess commands with
temporary paths. The first test run's `.test-tmp-p2-p1` folder was moved within the
workspace to the already ignored `.test-tmp/p2-p1`; no P1 test files were changed.
Other executed checks: `git status --short`, `git branch --show-current`,
`git diff --check`, file discovery and reads, and inline Python inspection of
recorded counts/duplicates. The inline aggregation was subsequently made
reproducible as `experiments.neural_networks.summarize` and executed. Final verification is recorded in
the AI journal. Raw data is kept locally under ignored `experiments/neural_networks/output/`; small
results, configurations, seeds, hashes and timings are retained in `experiments/neural_networks/results/`.
The pilot refuses to overwrite an existing report or P1 export; use new paths
for regeneration. Timings and NPZ container hashes may differ on regeneration.

P1 equivalent CLI syntax (reference only; this additional command was not run):

```powershell
..\.venv\Scripts\python.exe -B -m app.datasets automata/game_of_life.json experiments/neural_networks/output/example --width 20 --height 20 --trajectories 72 --steps 21 --seed 20261205 --densities 0.02 0.05 0.1 0.2 0.35 0.5
```

## Measured pilot

All grids are 20x20 with fixed boundaries and Moore neighbors, simulated for 21
steps (22 frames), then labeled at N=5,10,20. Binary automata use 12 trajectories
at each requested P(ID=1). Brian's Brain uses 24 trajectories per requested
total nonzero probability q: P(OFF)=1-q, P(FIRING)=P(DYING)=q/2. q is not a
crystal or live-cell density; it is an explicitly chosen distribution over its
different state semantics. Observed fractions fluctuate around requested values.

The three-trajectory, uniform-state generation-only benchmark took 0.2076 s for
Life, 0.1002 s for Crystal and 0.1985 s for Brain, before scaling to 72 histories.
These single short timings are feasibility checks, not precise throughput
measurements, and uniform-state distributions differ from the actual pilot.

Each table entry below is **positive / negative**. Each row uses independent
initial configurations, but its three horizons are correlated labels of the
same trajectories. Complete split-specific counts are in `results/*/counts.csv`.

| Automaton/run | Requested density/q | trajectories | N=5 | N=10 | N=20 |
|---|---:|---:|---:|---:|---:|
| Life | .02 | 12 | 12/0 | 12/0 | 12/0 |
| Life | .05 | 12 | 9/3 | 10/2 | 10/2 |
| Life | .10 | 12 | 3/9 | 6/6 | 6/6 |
| Life | .20 | 12 | 0/12 | 0/12 | 1/11 |
| Life | .35 | 12 | 0/12 | 0/12 | 0/12 |
| Life | .50 | 12 | 0/12 | 0/12 | 0/12 |
| Crystal | .02 | 12 | 0/12 | 8/4 | 12/0 |
| Crystal | .05 | 12 | 4/8 | 12/0 | 12/0 |
| Crystal | .10 | 12 | 12/0 | 12/0 | 12/0 |
| Crystal | .20 | 12 | 12/0 | 12/0 | 12/0 |
| Crystal | .35 | 12 | 12/0 | 12/0 | 12/0 |
| Crystal | .50 | 12 | 12/0 | 12/0 | 12/0 |
| Brain initial | .10 | 24 | 0/24 | 2/22 | 7/17 |
| Brain initial | .30 | 24 | 0/24 | 0/24 | 3/21 |
| Brain initial | .60 | 24 | 0/24 | 0/24 | 3/21 |
| Brain sparse | .02 | 24 | 21/3 | 22/2 | 22/2 |
| Brain sparse | .05 | 24 | 13/11 | 15/9 | 16/8 |
| Brain sparse | .10 | 24 | 1/23 | 3/21 | 11/13 |

The repeated Brain q=.10 condition uses different master seeds in the two runs;
it is not a duplicate cohort. Its label variation illustrates pilot uncertainty.

| Run | independent trajectories | N=5 | N=10 | N=20 | export seconds | bytes on disk |
|---|---:|---:|---:|---:|---:|---:|
| Life | 72 | 24/48 | 28/44 | 29/43 | 4.336 | 1,878,720 |
| Crystal | 72 | 52/20 | 68/4 | 72/0 | 3.101 | 1,878,310 |
| Brain initial | 72 | 0/72 | 2/70 | 13/59 | 4.982 | 1,891,518 |
| Brain sparse | 72 | 35/37 | 40/32 | 49/23 | 4.295 | 1,891,524 |

Export times include simulation, P1 subset materialization, checksums and writing;
they exclude subsequent loading, replay and report generation. Loading/checking
each export took approximately .05-.13 s; exact values are in `run.json`.
Total: **288 independent trajectories, 864 trajectory/horizon rows, 16.713 s
generation/export, 7,540,072 bytes (~7.19 MiB)** of raw P1 exports plus reports.
Each 72-trajectory cohort has 633,600 frame payload bytes; P1 also stores X/y
transition arrays, so the complete export is roughly three times the frame size.

Binary source splits are 50/11/11. Each 24-history Brain source uses 17/4/3,
aggregating to 51/12/9 per 72-history Brain run. Original P1 splits are preserved.
All 288 initial numeric grids are unique, even without automaton identity; there
are no exact same-automaton duplicates across any pilot sources/splits. No initial
grid was empty or already fixed. This does not exclude spatial symmetries,
near-duplicates or identical later frames. All exports passed P1 load verification;
All 288 labels/seeds and all density/horizon/split counts were also checked
against freshly loaded source exports using `experiments.neural_networks.summarize --verify-sources`.
16 histories (first and last of each source) were independently replayed through
the existing simulator and matched exactly. The other histories were not replayed.

## Interpretation and recommendation

Crystal's implemented rule makes every EMPTY cell with a CRYSTAL neighbor become
CRYSTAL and never removes crystals. Every nonempty 20x20 initial grid fills by
generation 19 at the latest (maximum Chebyshev distance); empty is already fixed.
Therefore N=20 is mathematically an all-positive task for this configuration,
not just a sampling accident. N=5 can be mixed near density .05, and N=10 near
.02, but covering the grid remains a simple geometry task with strong density
shortcuts. Keep Crystal as a diagnostic/demo, rather than the primary second NN
benchmark. A geometric covering-distance algorithm could solve its label exactly
without time-step simulation; that would be a particularly strong comparator if
the team insists on using Crystal.

Life's low-density cohorts collapse quickly, while high-density initial grids
mostly remain changing at these horizons. A requested-density lookup fitted on
pilot training labels gets 9/11 Life test examples correct at N=20, versus 8/11
for the training-majority baseline. Crystal's all-positive baseline gets 11/11.
These tiny exploratory test sets were inspected to choose the experiment and
must not be reused as a final untouched test set. The requested-density lookup
is a shortcut diagnostic, not a deployable baseline: final baselines should use
state proportions measured from G0, plus identity and horizon.

Brian's Brain is substantially imbalanced at higher activity. Its rules require
FIRING -> DYING -> OFF and OFF -> FIRING with exactly two FIRING neighbors.
In a fixed point, no FIRING or DYING cells can remain, so stabilization means
reaching all-OFF. Sparse q=.05 and .10 cohorts provide both labels even within
each density. Negatives mean not fixed within N, not never stabilizing.
An initial .02 cohort is again close to a trivial positive shortcut.

**Recommended first final experiment:** Life + Brian's Brain, 20x20, a single
fixed **N=20**, full histories through G21, with total nonzero probabilities
**.05 and .10 in equal proportions for each automaton**. For Life use [1-q,q];
for Brain use [1-q,q/2,q/2]. The measured selected pilot groups have Life 16/8
and sparse Brain 27/21 positive/negative labels. These proportions are estimates,
not guarantees of future samples. This same-density choice reduces one source
of identity bias while retaining mixed labels in both automata.

Propose 600 fresh trajectories per automaton (300 per distribution), 1,200 total,
using distinct new master seeds and frozen P1 trajectory splits. Use one Life
export with both densities, and two Brain probability-vector exports. Check
duplicates across exports. Expected P1 raw storage is about 31 MB, and generation
roughly 75-90 s on this environment based on observed per-trajectory costs;
these are extrapolations, not measured final-dataset results. Start with a small
fresh confirmation batch if budget is tight. Ensure both classes in validation
and test before training; avoid discarding difficult examples or balancing by
test outcomes. If a split is unusable, adopt a documented new generation policy
before model selection. Keep the naturally sampled distribution for reporting.

Use a new untouched final test cohort: these pilots are development data.
An N=5/10/20 variable-horizon experiment is a later extension; keep all horizons
of each trajectory grouped and provide N as a model input. Fixing N=20 first
avoids presenting 3x correlated examples as independent evidence.

## Proposed next phase (not implemented)

1. Agree on the two automata and freeze definitions/revision, seed policy, density
   distribution and horizon. Generate and audit fresh source exports. P1 code
   changes are unnecessary; coordinate export ownership and rules with P1.
2. Add PyTorch only in the next phase. Encode state IDs as three one-hot channels:
   Life DEAD/ALIVE plus an unused zero channel; Brain OFF/FIRING/DYING. Preserve
   the original state maps. Input is float32 `[B,3,20,20]`, with automaton identity
   one-hot `[B,2]`. For fixed N, record N=20 in checkpoint metadata; no varying N
   input is needed. A later model with varying N must explicitly receive it.
3. Implement `app/ml/model.py`: Conv(3,16,3,padding=1), ReLU, MaxPool(2),
   Conv(16,32,3,padding=1), ReLU, MaxPool(2), flatten 800 features, concatenate
   identity, Linear(802,64), ReLU, Linear(64,1). Use BCEWithLogitsLoss.
4. Add `app/ml/train.py`: deterministic seed configuration, modest CPU batches,
   Adam, early stopping/checkpoint selection on validation loss; choose any
   class weights using training data only. Log versions, source hashes and all
   hyperparameters. Compare against majority and identity-only baselines, plus
   a logistic model of observed initial state proportions/identity. For variable
   horizons, include N in every comparable model and baseline.
5. Add `app/ml/evaluate.py`: accuracy, precision, recall, F1, confusion matrices,
   support and positive rates, pooled and per automaton/density. Use the same
   test examples for every method, threshold frozen on validation, and report
   uncertainty rather than relying on a few examples. Examine failure grids.
6. Save state_dict plus architecture, state mappings, automaton definitions/hashes,
   fixed horizon, preprocessing version, split/source hashes, seed and threshold.
   Add `app/ml/predict.py` to validate G0/identity and run only preprocessing and
   model inference. It must not import or call the simulator. Scope claims to
   these known rule definitions; an identity one-hot does not learn arbitrary
   unseen automata/rules.
7. Test tensor alignment, checkpoint round-trip, CPU inference and absence of
   simulator calls. Run exact simulations separately to verify held-out labels
   and demonstrate prediction errors; no inference-time simulation is required.
   Prepare a short demo showing G0, predicted probability, exact offline label
   and an oscillator failure case. Do not select only successful examples.

The present code requires only existing NumPy/P1 dependencies. No blockers were
encountered. Main open decisions are the scientific task and final sample budget.
The full original AI conversation export remains unavailable in this workspace;
the captured user request and factual session journal are explicitly partial
records, not a fabricated complete transcript.
