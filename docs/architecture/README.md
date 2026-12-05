# CellLab architecture and developer navigation

The [main architecture document](../ARCHITECTURE.md) describes current components
and data flows. This guide provides the source-reading order and relocation
navigation; [ROADMAP.md](../ROADMAP.md) records remaining team work.

Phase 6 changes locations and references only. The validated Phase 4 functionality
is retained. Phase 5 remains discontinued. No dataset or model was regenerated.

| Responsibility | Location | Original contribution |
|---|---|---|
| Exact simulation and runner | `backend/app/engine/` | Existing L6 engine, unchanged |
| Deterministic histories, trajectory splits, archive format/loader | `backend/app/datasets/` | P1 |
| State mapping, dense/sparse/packed codecs and headers | `backend/app/representation/` | P1, shared with P4 |
| Offline dataset/representation experiments | [dataset_generation](../../backend/experiments/dataset_generation/README.md) | P1 |
| Reusable NN preprocessing, models, fitting and inference | `backend/app/ml/` | P2 |
| NN pilot, Phase 2 fitting tools, Phase 3 comparison and Phase 4 evidence | [neural_networks](../../backend/experiments/neural_networks/README.md) | P2 |
| Installed selected model | `backend/artifacts/ml/phase3-selected/model.pt` | Frozen Phase 3 hybrid, seed 42, .60 threshold |
| HTTP adapter | `backend/app/api/main.py`, `backend/app/api/ml.py` | Existing simulator API and optional P2 router |
| React UI and ML view | `frontend/src/App.tsx`, `frontend/src/ml/` | Existing GUI, unchanged behavior |
| Automated verification | `backend/tests/`, `frontend/src/**/*.test.tsx` | Existing tests, relocated fixture/import references |
| Experiment guides/reports | [experiment index](../experiments/README.md) | Original P1/P2 attribution retained |
| Historical AI records | `docs/ai-interactions/`, `docs/AI_Interactions.md` | Preserved verbatim; relocation notes appended separately |

The frontend calls `/api/...` through the Vite development proxy to FastAPI on
port 8000. ML prediction uses only numeric G0 and automaton identity. The optional
Torch/model load is cached and checksum-verified; missing ML dependencies do not
disable the simulator. Exact verification remains a separate request through the
isolated `app/ml/verification.py` adapter. It checks G0 through G21 for N=20.
No P3/Q2 implementation was found in this checkout; this refactor adds no Q1–Q5
algorithms and does not change compression.

## Read the neural network implementation in this order

1. [contract.py](../../backend/app/ml/contract.py): supported known rules, state maps,
   20×20/N=20 input contract and checkpoint validation.
2. [preprocessing.py](../../backend/app/ml/preprocessing.py): fixed-point targets and
   preservation of P1 trajectory splits; offline only.
3. [encoding.py](../../backend/app/ml/encoding.py): dense three-channel one-hot G0
   plus two-component automaton identity.
4. [model.py](../../backend/app/ml/model.py) and
   [architectures.py](../../backend/app/ml/architectures.py): original CNN and the
   compact/hybrid/MLP comparison. The selected hybrid has 10,497 parameters.
5. [train.py](../../backend/app/ml/train.py),
   [selection.py](../../backend/app/ml/selection.py),
   [baselines.py](../../backend/app/ml/baselines.py),
   [evaluate.py](../../backend/app/ml/evaluate.py),
   [metrics.py](../../backend/app/ml/metrics.py): reusable training/evaluation pieces.
6. [phase3_train.py](../../backend/experiments/neural_networks/phase3_train.py) and
   [phase3_evaluate.py](../../backend/experiments/neural_networks/phase3_evaluate.py):
   frozen offline three-seed study orchestration.
7. [predict.py](../../backend/app/ml/predict.py),
   [service.py](../../backend/app/ml/service.py): direct simulator-free inference.
8. [presentation.py](../../backend/app/ml/presentation.py),
   [ml.py](../../backend/app/api/ml.py),
   [NeuralNetwork.tsx](../../frontend/src/ml/NeuralNetwork.tsx): saved results,
   optional API integration and existing GUI.

The selected model remains fixed N=20 for Life and Brian's Brain. It has not
established a statistically reliable advantage over the state-proportion
baseline. Relocation changes no scientific claims or metrics.

## Paths, history and local artifacts

See [old/new mapping](RELOCATION.md), [complete file mapping](phase6/moves.json)
and the [Phase 6 report](phase6/REPORT.md). `experiments/paths.py` resolves old
paths embedded in immutable offline records; it is not an import shim and is not
used by runtime inference. Scientific identifiers such as `celllab.p1.v2` and
`celllab.p2.nn.v3` stay unchanged. Current source imports use `experiments.*`.

Generated NN `output/`, training `runs/`, caches and installed runtime weights
remain ignored. The small delivered P1 demo/fixtures remain available as before.
No Git index/staging operation was performed. Recommend distributing the exact
51,621-byte checkpoint as a small versioned team/release asset with its SHA-256;
Git LFS is unnecessary for this size. Publishing or tracking it still requires
the team's explicit decision. Nothing was committed, uploaded or pushed.
