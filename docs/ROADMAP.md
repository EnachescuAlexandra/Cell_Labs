# CelLab development roadmap

Status reflects this checkout. Work on other teammates' branches must be reviewed
before it is described as integrated. The [architecture](ARCHITECTURE.md) documents
implemented behavior; [experiment guides](experiments/README.md) document measured
studies and reproduction.

## Completed functionality

| Area | Implemented scope |
| --- | --- |
| L6 simulation | JSON definitions/rules, structural/semantic/grid validation, synchronous generic stepping, N-step runner with optional history, CLI, compatible custom definitions, legacy snapshots and versioned experiment recovery. Crystal Growth uses the same engine. |
| P1 / Deliverable 3 datasets | Deterministic seeded trajectories, numeric state mapping, verified NPZ/JSON archives, trajectory-level splits and reusable dense, sparse and bit-packed representations. Shared fixtures and measured benchmarks are preserved. |
| P2 Phases 1–3 | Stabilization-label preprocessing/pilots, initial CNN, then four-architecture/three-seed comparison with baselines, validation-based selection and independent confirmatory evaluation. |
| P2 Phase 4 / final functional scope | Optional ML API, cached checkpoint loading, direct G0 prediction, separate bounded exact verification, editable initial grids, seeded generation, curated examples and saved experimental dashboard. Known Life/Brain rules, 20×20, fixed N=20 only. |
| Web application | FastAPI simulation/validation/storage routes and React/TypeScript views with history navigation, playback, custom JSON, save/recovery and original-four Run All. |
| Phase 6 organization | Experiment tools/evidence relocated by responsibility; installed model separated from historical training runs; imports, paths, active guides and ignore rules updated. P1/P2 attribution and historical records retained. |

The selected hybrid CNN has 10,497 parameters, seed 42 and threshold .60. Its
reported confirmatory accuracy is 69.50%; it has not established a statistically
reliable advantage over the initial-state-proportion baseline. Probabilities are
uncalibrated. These findings remain part of the completed work, not a reason to
continue searching for architectures or better scores.

Phase 5 configurable-horizon classification/cell-count regression was intentionally
discontinued. It is not implemented and is not part of the remaining P2 backlog.
RL, new automata and new prediction targets are outside the final P2 scope.

## Pending team integration and handoff

- **P3 exact questions:** review and integrate the team's general Q1–Q5 algorithms
  when available. They are not integrated in this checkout. Agree exact semantics,
  interfaces and shared verification before replacing the narrow P2 stabilization
  adapter; distinguish bounded observations from claims about all future states.
- **P4 compression:** coordinate against the existing P1 state/representation
  contracts and relocated fixtures. P1's sparse/packed codecs are already complete;
  that does not establish completion of a separate P4 contribution. Verify the
  teammate's implementation and integration independently.
- **L13 descriptions/parser:** the earlier plan was a bounded local vocabulary
  mapped to the JSON rule language, using existing validators and explicit errors
  for ambiguous/unsupported input. This capability is not integrated here. Confirm
  team ownership/status before implementation; do not add runtime agent calls.
- **Model distribution:** provide teammates the exact selected 51 KB checkpoint
  with its checksum and installer instructions. A small versioned team/release
  asset is recommended; no published asset is supplied by this work. The GUI can
  run the normal simulator without it, but neural prediction and pretrained-model
  tests require the optional Torch dependency and checkpoint.
- **AI documentation:** import available original conversation/tool exports and
  identify owners. Existing request captures and factual journals are explicitly
  partial; do not invent missing exports. The missing historical P1 specification
  remains documented in the [relocation guide](architecture/RELOCATION.md).
- **Final review/demo:** review shared imports and paths with P1/P3/P4, resolve
  merge conflicts, rerun integrated tests, cross-review contributions and rehearse
  the presentation. Demonstrate both model successes and errors. Keep Phase 1–4
  results, checkpoints and historical evidence intact.

## Optional maintainability and deployment follow-ups

These are deferred improvements, not missing Deliverable 3 functionality:

- The CLI repeats `ExperimentConfig` construction and validation. A shared
  orchestration operation could reduce duplication after compatibility review.
- Recovery reads JSON to choose a loader and again inside that loader. A common
  dispatcher could avoid the duplicate read while preserving validation.
- `ExperimentConfig` remains in the runner and includes a save preference that
  the runner does not execute. Moving it to shared models would require import
  compatibility review.
- Storage returns dictionaries and imports the legacy default save location.
  The existing API already accepts an injectable save directory; broader typed
  storage results remain an optional cleanup.
- Engine and validator duplicate neighborhood offsets/comparisons. Any shared
  implementation needs geometry/conflict regression coverage and team agreement.
- `app/database` and `app/services` remain empty markers, not missing API layers.
  FastAPI, NumPy and HTTPX are already used; no service layer or dependency removal
  is needed merely to fill those packages.
- Public hosting would need execution/history limits, cancellation or jobs,
  authentication and appropriate persistence durability. Current execution and
  replay are synchronous, history is unbounded, and JSON storage is nontransactional.
  None of these deployment features is claimed as implemented.

## Historical proposed division of work

The original planning suggestion is retained below. It is not the current
assignment register and does not override the documented P1/P2 contributions or
the team's P3/P4 agreements.

| Member | Originally proposed responsibility | Cross-review |
| --- | --- | --- |
| 1 | Engine reuse, simulation analysis, dataset generation | Parser semantics and automaton regressions |
| 2 | L11 NN/RL experiment, evaluation, reproducibility | Dataset splits and analysis results |
| 3 | L13 parser, FastAPI contracts and persistence integration | API validation and error handling |
| 4 | React + TypeScript interface, end-to-end tests, demo integration | Usability and documentation accuracy |

All members should preserve their available original AI exports, review another
member's changes and rehearse the final presentation. Current navigation and
attribution are in the [architecture guide](architecture/README.md).
