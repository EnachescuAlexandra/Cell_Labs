# CelLab architecture

This document describes the current implementation in this checkout. L6 simulation,
P1 dataset/representation work and P2 Phases 1–4 are implemented; Phase 6 relocated
experiments without changing their behavior. Phase 5 was discontinued. See the
[developer navigation guide](architecture/README.md) for a source-reading order
and the [roadmap](ROADMAP.md) for work that still requires team integration.

## Implemented modules

Paths below are relative to `backend/`.

| Module | Responsibility |
| --- | --- |
| `main.py` | Console menu, JSON loading, parameter prompts, display, save selection, and recovery dispatch. Options 1-4 select bundled examples; 5 runs those four once without prompts; 6 recovers saves; 7 loads another compatible JSON path. |
| `app/models/automaton.py` | Pydantic definition: dimensions, states, neighborhood, fixed boundary, keep default, and rules. |
| `app/models/rule.py` | Transition and neighbor-count condition schemas. |
| `app/validators/validation_service.py` | Uniform structural, semantic, and grid validation results. |
| `app/validators/automaton_validator.py` | Grid shape/state checks, rule references, impossible conditions, and conflicting destinations. |
| `app/engine/simulator.py` | Neighbor lookup, numeric comparison evaluation, and one synchronous `next_generation` step. |
| `app/engine/runner.py` | Strict `ExperimentConfig` and N-step execution using the single-step engine. Preserves the input; optional history contains generations 0 through N. No console or storage I/O. |
| `app/storage/json_storage.py` | Legacy single-transition JSON snapshots and validated recovery. |
| `app/storage/experiment_storage.py` | Separate version 1 experiment records, optional history, grid validation, and replay verification on save/load. |
| `app/datasets/` | P1 deterministic initial-grid/trajectory generation, trajectory-level splits and verified NPZ/JSON archive loading. |
| `app/representation/` | P1 state-to-ID mapping and reversible dense, sparse and bit-packed representations with format metadata. |
| `app/ml/` | P2 offline preprocessing, dense tensor encoding, architectures, training, baselines, evaluation, checkpoint validation and direct inference. |
| `app/api/main.py`, `app/api/ml.py` | Existing simulation/storage HTTP adapter and optional `/api/ml` router. |
| `experiments/dataset_generation/` | Original P1 tools, shared fixtures, demonstration archives and measured representation benchmarks. |
| `experiments/neural_networks/` | Original P2 pilot/study tools, frozen protocols, saved results, curated inputs and GUI evidence; local datasets and training runs are ignored. |
| `artifacts/ml/phase3-selected/model.pt` | Ignored installed runtime checkpoint, separate from historical training artifacts. |
| `automata/`, `saved_runs/` | Definitions with initial grids; persisted records and tracked saved examples. |

`app/database` and `app/services` remain empty markers; they are not required service
layers. `frontend/` provides the React + TypeScript + Vite application. The original
Simulation view and the Neural Network view share `src/Grid.tsx` and state colors;
cell painting is enabled in the ML initial-grid editor.

## Data flow

```mermaid
flowchart TD
    J[JSON definition and initial grid] --> C[Console orchestration]
    C --> V[Pydantic and semantic/grid validation]
    V --> R[Experiment runner: N steps]
    R --> E[Generic synchronous transition engine]
    E --> R
    R --> D[Display initial/final and optional history]
    R --> S[Optional snapshot or versioned experiment save]
    S --> F[JSON files]
    F --> L[Load and validate; replay experiment records]
    L --> D
```

The CLI reads `automaton` and `initial_state`, validates them, and parses an optional sibling `experiment` object. Its fields are `generations` (positive strict integer, default 1), `retain_history` (default false), and `save_result` (default false). The CLI can override these defaults. Saving remains a CLI/storage responsibility; the runner does not act on `save_result`.

Rules match the current cell's source state and all neighbor-count conditions. Each step reads only the previous grid and creates a new grid. N steps are executed even if the state stabilizes. Without retained history, stepping memory is independent of N; retained history requires N+1 grids.

One step without history uses the original snapshot fields. Other runs use `cellab-experiment`, version 1, with parameters, initial/final states, and optional history. Legacy loading validates configuration and grids; experiment loading also replays transitions. Recovery displays results rather than resuming simulation. Writes are plain JSON and are not transactional.

## Dependencies

`backend/requirements.txt` declares Pydantic 2, pytest 9, FastAPI with standard
extras, NumPy and HTTPX. NumPy is used for numeric histories, state representations,
labels, metrics and inference preprocessing. HTTPX supports API tests through
TestClient. Optional PyTorch is declared in
`backend/experiments/neural_networks/requirements.txt`; optional report plotting
uses the adjacent `requirements-plots.txt`. The normal simulator does not require
Torch or model weights. React and React DOM are frontend runtime dependencies;
Vite, TypeScript, Vitest, jsdom and Testing Library provide development tooling.
`frontend/package-lock.json` fixes resolved versions. Installation commands are in
the [root README](../README.md) and [NN guide](../backend/experiments/neural_networks/README.md).

## Datasets, representations and offline ML

P1 reuses the existing engine to generate complete numeric histories. Local PCG64
random seeds, automaton definitions, ordered state maps, split membership and
archive checksums are retained in JSON metadata. NPZ archives contain histories
and transition subsets; the loader validates their integrity. Splits are assigned
by trajectory before deriving transition or phenomenon examples.

Dense grids use unsigned numeric state IDs. Sparse records store non-default
positions and values; bit-packed records encode IDs using the required bit width.
These are reversible P1 storage representations, not alternative neural-network
operators. Neural computation uses standard dense float32 tensors. See the
[P1 contract and benchmark guide](../backend/experiments/dataset_generation/README.md).

P2 derives fixed-point labels from adjacent-frame equality: positive iff some
t in 0…20 has G(t)=G(t+1). Histories must include G21; oscillators are not fixed
points. The model receives only G0 and automaton identity, including proportions
computed from G0. Encoding produces three one-hot state channels and a two-value
identity vector using the actual Life/Brain state mappings. Training and validation
are offline; test/confirmatory examples do not select checkpoints or thresholds.

`model.py` contains the initial CNN; `architectures.py` contains the compact,
hybrid and MLP candidates. `train.py`, `baselines.py`, `selection.py`, `metrics.py`
and `evaluate.py` provide reusable experiment components. Phase 3 orchestration
under `experiments/neural_networks/` compares four architectures and three fixed
training seeds. The selected hybrid combines convolutional features, identity
and training-standardized initial-state proportions. Frozen results and scientific
limitations are in the [Phase 3 report](experiments/neural_networks/phase3/REPORT.md).

```mermaid
flowchart LR
    Seeds[Seeded initial grids and known rules] --> P1[P1 generator using existing engine]
    P1 --> Archives[NPZ histories and JSON metadata]
    Archives --> Split[Preserved trajectory splits]
    Split --> Labels[Offline fixed-point labels through G21]
    Split --> Inputs[Dense G0 encoding and identity]
    Inputs --> Fit[Offline models and baselines]
    Labels --> Fit
    Fit --> Select[Validation checkpoint and threshold selection]
    Select --> Heldout[Held-out evaluation and saved results]
    Select --> Weights[Versioned selected checkpoint]
```

## Runtime model and experiment evidence

The deployed reference remains `celllab.p2.nn.v3`: hybrid CNN, 10,497 parameters,
seed 42, threshold .60, known Game of Life/Brian's Brain rules, 20×20, fixed N=20.
It does not support arbitrary rules, grids or horizons. Probabilities are
uncalibrated, and the study establishes no statistically reliable advantage over
the initial-state-proportion baseline.

`PredictionService`/`Predictor` validate the checkpoint contract and run direct
inference without importing or executing the engine. The ML API lazily loads and
caches the checksum-verified model. Default discovery prefers
`backend/artifacts/ml/phase3-selected/model.pt`, then the historical selected file
under `backend/experiments/neural_networks/runs/phase3/selected/`.
`CELLLAB_ML_CHECKPOINT` can override the file location. The installer verifies the
frozen SHA-256; startup does not regenerate datasets or retrain models.

Weights and generated datasets/training runs remain ignored. The recommended
51 KB team/release asset distribution is documented but no asset was published
by this work. Teammates need the supplied checkpoint for neural prediction and
pretrained-model tests. Without it or Torch, normal simulation, saved results and
separate exact verification remain usable; prediction reports unavailability.

Machine-readable results consumed by `presentation.py` remain under
`backend/experiments/neural_networks/results/`. Human reports are linked from the
[experiment index](experiments/README.md); the
[relocation guide](architecture/RELOCATION.md) maps historical paths without
rewriting frozen provenance. Original P1/P2 attribution, experimental results and
AI records are retained. Missing conversation exports and the historical P1
specification are documented gaps, not reconstructed source documents.

## Rule language and limits

The grid is rectangular (dimensions 1-100), with one declared string state per cell. Radius-one Moore or von Neumann neighborhoods omit out-of-grid positions; boundary cells still update. Conditions compare a state's neighbor count against an integer constant 0-8 using `==`, `!=`, `<`, `<=`, `>`, or `>=`. Conditions are AND-combined. Empty conditions mean unconditional transition; no matching rule means keep the state.

Rule order gives no priority. Overlapping matches may share a destination, but different destinations conflict. Semantic validation checks feasibility against actual grid geometry, not reachability from the initial grid. Positional checks, wrapping, stochastic transitions, arithmetic updates, agent movement, and arbitrary expressions are unsupported. The engine is generic within this language, rather than universal.

## Adding an automaton

Create a JSON object with `automaton` and `initial_state`, following an existing file's schema. An optional `experiment` object supplies defaults. Use existing declared states and supported conditions, and avoid conflicting or impossible rules. Select menu option 7 and enter the filename relative to `backend/automata`, or an absolute path. No Python edit is required. Run ALL intentionally remains limited to its original four registered examples.

`crystal_growth.json` demonstrates this path: a center seed becomes a 3x3 crystal block at generation 1, then the entire 5x5 grid at generation 2. The existing `>= 1` condition adds 16 cells at generation 2, including the four corners. The filled grid is a fixed point.

## Tests

- `test_models.py`: structural constraints and aliases.
- `test_initial_state.py`: grid dimensions and state membership.
- `test_semantic_validation.py`: impossible conditions and conflicting rules.
- `test_validation_service.py`: combined validation and error reporting.
- `test_l6.py`: exact original automaton transitions, unchanged input, snapshot round trip.
- `test_experiments.py`: runner equivalence/history, strict counts, legacy and local experiment saves, versioned storage corruption, and CLI success/error paths.
- `test_crystal_growth.py`: exact generation 1, filled generation 2 including corners, and subsequent fixed-point steps using the generic engine.
- `test_p1_representation.py`, `test_p1_datasets.py`, `test_p1_l11.py`: reversible representations, archives, deterministic generation and trajectory splits.
- `test_api.py`: existing simulation, validation and storage HTTP behavior.
- `test_ml_preprocessing.py`, `test_ml_experiment.py`, `test_ml_phase3.py`, `test_ml_api.py`: labels, model contracts, training/evaluation controls, inference isolation and optional ML API behavior.
- Frontend tests: simulation controls and the ML editor, separate prediction/verification, stale-result handling and saved metrics rendering.

Run from `backend` with `..\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp=.test-tmp -q`.
The full ML suite requires optional Torch and the selected checkpoint. From
`frontend`, run `npm.cmd test`, `npm.cmd run typecheck` and `npm.cmd run build`.

## Implemented web architecture

React owns visualization, forms, navigation and result presentation. FastAPI owns
request validation, simulation invocation, persistence access and structured
errors. Python remains the only transition implementation. The Neural Network
section provides an editable 20×20 G0, state legend, P1 seeded random generation,
curated inputs and compatible simulator-G0 reuse. Editing inputs invalidates both
displayed and pending prediction/verification results. The normal simulator still
supports its wider compatible definition/grid contract.

```mermaid
flowchart LR
    UI[React Simulation and Neural Network views] -->|JSON HTTP via Vite proxy| API[FastAPI]
    API --> Sim[Simulation and storage routes]
    Sim --> V[Existing validation and runner]
    V --> E[Existing synchronous engine]
    Sim --> S[Existing JSON storage]
    API --> ML[Optional ML router]
    ML -->|Explicit prediction request| Infer[G0 encoding and cached PredictionService]
    Weights[Verified runtime checkpoint] --> Infer
    ML -->|Separate verification request| Verify[Bounded P2 verification adapter]
    Verify --> V
    ML -->|Results request| Results[Saved Phase 2 and Phase 3 results]
    ML -->|Initial-grid request| Initial[P1 seeded G0 generation only]
```

Synchronous API routes execute in FastAPI's worker thread pool. Models reuse AutomatonDefinition and ExperimentConfig. Built-in paths are allowlisted. Uploaded JSON is data rather than a path. Save identifiers are simple names restricted to the existing save directory; symbolic-link records are rejected. Save results are replay-checked before writing. Legacy recovery preserves structural-validation semantics; experiment recovery also verifies transitions.

React holds the original configuration, a sparse map of actual generation grids, the viewed index, and final index. Without returned history only known endpoints are kept. Previous jumps over unavailable generations, which are never fabricated. A synchronous request lock prevents overlapping operations. Reset increments a request token to reject late results. Loading and recovering stop playback; playback schedules one timeout after the preceding request completes. Saving uses the original initial grid and final index, with history only when enabled and complete; partial history becomes null.

The dedicated `/api/ml` router exposes capabilities, compatibility, prediction,
initial-grid generation, curated examples, saved results/curves and exact
verification. **Predict with Neural Network** does not simulate. **Verify with
Simulator** is a separate action using the same G0 and known rules; the isolated
P2 adapter checks through G21 and returns the first fixed-point generation and
stable grid, or a bounded negative result. It is not a general P3 Q2 subsystem.
No compatible general Q1–Q5 implementation is integrated in this checkout.

The Neural Network results view reads actual saved Phase 2/3 artifacts. It
distinguishes validation from confirmatory evaluation and seed-42 results from
three-seed means, with architecture/baseline comparisons, confusion matrix,
per-automaton/density metrics, learning curves and scientific caveats. Curated
demonstrations compute predictions at runtime and are not an evaluation dataset.

Local Vite proxies /api to FastAPI. No deployment, authentication, background job queue, or server-computation cancellation is provided. Positive generation counts have no upper cap, matching the runner; large runs/history can consume substantial time and memory. Storage remains nontransactional JSON. Endpoint and verification details: [WEB_INTERFACE.md](WEB_INTERFACE.md).
