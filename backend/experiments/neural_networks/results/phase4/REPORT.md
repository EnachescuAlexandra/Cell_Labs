# Phase 4: local neural network GUI integration

This phase adds an optional FastAPI router and a Neural Network section to the
existing React dashboard. It does not retrain, select a new model, change the
threshold, regenerate evaluation cohorts, or alter simulator/P1/P4 code.

## Architecture and integration

The existing application has a single `app/api/main.py` factory with structured
JSON errors, a Vite/React/TypeScript `frontend/src/App.tsx`, and no existing grid
editor. The original renderer and state colors are now shared through
`frontend/src/Grid.tsx`; only the ML view enables painting. The main view adds a
two-button section selector. All original simulation/save/recovery workflows
remain in the default Simulation section. Switching to ML stops playback.

No P3/Q2 implementation exists in this checkout. `app/ml/verification.py` is a
bounded N=20 adapter around the existing runner, not a general question service.
It generates G0–G21 and reuses P2 `stabilization_labels`. A block is fixed at t=0;
a repeated oscillator is not a fixed point. An unobserved fixed point by t=20
does not imply that stabilization can never occur. Coordinate with P3 before
replacing this adapter with a future equivalent Q2 implementation.

## API

All routes below are under `/api/ml`:

| Method | Route | Behavior |
|---|---|---|
| GET | `/capabilities` | Frozen model contract, parameter count, availability, uncalibrated status |
| POST | `/predict` | Cached PredictionService inference from numeric G0 and identity only |
| POST | `/compatibility` | Validate trained grid/rules/horizon contract without loading weights or simulating |
| POST | `/verify` | Explicit separate exact simulation through G21; label, first fixed t, stable grid |
| POST | `/initial` | Reuse seeded P1 initial-grid generation; no simulation |
| GET | `/examples` | Six curated inputs and provenance, without baked-in predictions |
| GET | `/results` | Read saved Phase 2/3 results through the existing results loader |
| GET | `/results/curves` | Original saved Phase 3 learning curves |

Prediction/verification input: `{"automaton":"life"|"brain","grid":20x20 integer
state IDs,"horizon":20,"definition":optional full trained definition}`. Symbolic
states are mapped using the actual saved definitions: Life DEAD/ALIVE; Brain
OFF/FIRING/DYING. Floats, booleans, invalid states, other grids/horizons and rule
substitutions are rejected with structured 422 errors. Missing optional model
or dependencies produce 503 for prediction and explanatory capabilities. The
base simulator, results and exact verification do not require Torch.

The cache loads once per app under a lock, checks the frozen SHA-256, and
reloads only when file size/mtime changes. A failed dependency load is retried
after a file change or backend restart. Cold loading may take several seconds;
the UI shows a capabilities loading state. No engine import occurs on the
standalone router prediction path; the full simulator application naturally
already imports its own engine. No simulation executes during prediction.

## Model distribution

Version `celllab.p2.nn.v3`, hybrid CNN, 10,497 parameters, seed 42, threshold .60,
20×20, N=20. Original weights remain at `p2/runs/phase3/selected/model.pt`.
The portable local destination is `p2/artifacts/phase3-selected/model.pt`.
Both locations are ignored by Git. Environment variable `CELLLAB_ML_CHECKPOINT`
overrides the destination; the legacy source is used if no installed copy exists.

The 51,621-byte selected checkpoint SHA-256 is
`b1352f0e2949302bee58a9afa9b759774b30522ef112894086bf7552e55967a4`.
`python -m p2.install_model PATH_TO_MODEL` verifies the digest against saved
selection metadata and refuses to overwrite a different local model.

Recommended handoff: distribute this exact small file as a versioned team/release
asset with its checksum, together with the repository's saved results and
definitions. No release, upload, commit or push was performed. A clean checkout
will need that asset; it can still run the normal simulator without it. Full
dataset regeneration and retraining are unnecessary for launch.

## Actual curated demonstrations

Inputs came from the historical Phase 2 test archives, selected to cover both
successes and errors. This is explicitly a curated demonstration collection,
not an unbiased additional evaluation. The frozen model was not tuned.
The GUI recomputes every prediction; separate exact verification was performed
both offline and through the live browser/API.

| ID | Automaton | Probability | NN label | Exact label | First fixed t |
|---|---|---:|---:|---:|---:|
| life-1 | Life | .912514 | 1 | 1 | 5 |
| life-2 | Life | .769660 | 1 | 0 | absent through N |
| life-3 | Life | .564889 | 0 | 0 | absent through N |
| brain-4 | Brain | .776165 | 1 | 1 | 3 |
| brain-5 | Brain | .625247 | 1 | 0 | absent through N |
| brain-6 | Brain | .490810 | 0 | 0 | absent through N |

`demonstrations.json` records offline verification; `browser.json` records actual
live API predictions and truth checks. Predictions below .60 are negative even
when they exceed .50. Probabilities remain uncalibrated.

## Results shown, not recomputed

The dashboard distinguishes validation architecture selection, selected seed-42
confirmatory metrics, three-seed confirmatory means, development test metrics,
and the different Phase 2 test cohort. It displays four architectures, all three
baselines, support, confusion matrix, per-automaton/density metrics, actual class
counts and saved learning curves. Warm CPU inference measurements exclude model
loading, HTTP, rendering and verification. Original scientific reports remain
unchanged; the historical Phase 3 note that no GUI existed is contextualized.

Seed-42 confirmatory accuracy is .695, macro F1 .689893, confusion matrix
`[[170,58],[125,247]]`. The proportion baseline accuracy is .690 and macro F1
.684945. The paired bootstrap macro-F1 difference interval [-.022266,.030691]
includes zero: there is no statistically reliable established advantage. Brian
activity .10 positive recall is 3/63 (.047619). These weaknesses are visible.

## Validation and commands

Run from `backend` unless otherwise stated:

```powershell
..\.venv\Scripts\python.exe -m p2.gui_examples
..\.venv\Scripts\python.exe -m p2.install_model p2/runs/phase3/selected/model.pt
..\.venv\Scripts\python.exe -m pytest tests/test_ml_api.py -q --basetemp=.test-tmp/phase4-api
..\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.test-tmp/phase4-full
```

Run from `frontend`: `npm.cmd test`, `npm.cmd run build`. No lint script is
configured. From the repository root: `.venv/Scripts/python.exe -m pip check`
and `git diff --check`. Browser verification requires local servers and the
test-only package installed with `.venv/Scripts/python.exe -m pip install
playwright`; then `.venv/Scripts/python.exe backend/p2/browser_check.py`. It uses
the installed Microsoft Edge headlessly, without downloading a browser. This
optional tool is not a runtime dependency.

Initial development checks exposed a wrong working directory for the example
script, PowerShell's blocked `npm.ps1`, sandboxed esbuild directory access, a
jsdom `import.meta.url` fixture issue, missing Node filesystem type declarations,
and the browser's five-second timeout during a cold model load. They were
resolved with the documented backend working directory, `npm.cmd`, approved
esbuild execution, direct JSON test imports, `resolveJsonModule`, and a longer
browser assertion timeout. No failed check is represented as a successful run.
The first focused pytest run passed 21 tests with a cache-path warning; the full
run disabled pytest's cache provider and passed 250 tests without that warning.

## Files and coordination

New backend files: `app/api/ml.py`, `app/ml/presentation.py`,
`app/ml/verification.py`, `tests/test_ml_api.py`, `p2/install_model.py`,
`p2/gui_examples.py`, `p2/gui_examples.json`, `p2/browser_check.py`, and this
Phase 4 evidence directory. Existing `app/api/main.py` receives only router
registration and its cheap runtime container. No P1, engine or compression code
was edited. Existing P2 preprocessing, service, model and results loader are reused.

New frontend files: `src/Grid.tsx`, `src/ml/NeuralNetwork.tsx`,
`src/ml/ResultsDashboard.tsx`, `src/ml/types.ts`, `src/ml/ml.css`,
`src/ml/NeuralNetwork.test.tsx`. `src/App.tsx` adds navigation and shares the grid;
`tsconfig.json` enables JSON imports for real-artifact test fixtures. No new
frontend dependency or runtime service was added.

Updated documentation: `p2/README.md`, `docs/WEB_INTERFACE.md`, AI interaction
index/log and the preserved Phase 4 request. `p2/.gitignore` ignores installed
weights and local browser profiles. Potential shared-file merge conflicts are
`app/api/main.py`, `frontend/src/App.tsx`, `frontend/tsconfig.json` and the shared
documentation. P3 should agree on verification semantics before integration;
no P3 dependency blocks this implementation.

Remaining limits: local development HTTP servers, synchronous bounded verification,
no authentication/deployment/job cancellation, only the trained known rules and
20×20/N=20 contract, no calibrated probabilities or demonstrated reliable CNN
advantage. New inference inputs may be outside the sampled activity distribution.
The checkpoint asset still needs a team distribution decision; it is installed
locally and has not been published. Raw datasets are unnecessary for GUI launch.

## Final measured checks

- Focused new backend API suite: **21 passed** in 24.57 s (one pytest cache-path warning).
- Complete backend suite: **250 passed** in 60.44 s, cache provider disabled.
- Frontend suite: **14 passed** (5 existing, 9 new), 17.67 s.
- TypeScript and Vite production build: passed; 34 modules, final build 1.84 s.
- `pip check`: no broken requirements; `npm.cmd ls --depth=0`: consistent.
- `git diff --check`: passed; Git emitted only its LF/CRLF advisory.
- Installed Edge headless browser: six real curated cases, separate verification,
  original simulator stepping, seeded generation, stale clearing, real plot and
  metrics, 390-pixel mobile overflow check; no page errors. Screenshots reviewed.
  This was automated real-browser verification, not a manual interactive session.
- **326 previous artifact files are byte-identical**; installed weights match the
  original selected checkpoint. See `checks.json` and `preserved_artifacts.json`.

Additional fallback tests caught a missing-metadata UI crash during development;
the final suite verifies the fix. A test-fixture type inference issue was also
fixed before the final successful TypeScript/build run. No failures remain.

Screenshots: [Life error](life-incorrect.png), [Brain error](brain-incorrect.png),
[dashboard](experimental-dashboard.png), [mobile dashboard](dashboard-mobile.png).
