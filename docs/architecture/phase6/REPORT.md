# Phase 6 organizational refactor

Branch: `feature/nn-experiment`. Date: 2026-12-05. Functional baseline: Phase 4.
Phase 5 remains intentionally discontinued. No simulation, dataset, representation,
ML architecture, training methodology, scientific metric or GUI behavior changed.
No experiment was rerun, dataset regenerated, model retrained, commit created or
artifact published. The required automated suite still exercises temporary test
fixtures as before; it does not overwrite the preserved experiment archives.

## Original and final layout

Original relevant layout:

```text
backend/
  app/{engine,datasets,representation,ml,api,...}/
  p1/{demo,fixtures,benchmark.py,fixtures.py,benchmark.csv,*.md}/
  p2/{pilot.py,phase3_*.py,...,*protocol.json,gui_examples.json,
      results/,output/,runs/,artifacts/}/
  tests/
frontend/src/
docs/{AI_Interactions.md,ai-interactions/,WEB_INTERFACE.md,...}
```

Final layout:

```text
backend/
  app/{engine,datasets,representation,ml,api,...}/
  experiments/
    paths.py                         # immutable offline recorded-path resolution
    dataset_generation/              # original P1 tools/demo/fixtures/benchmarks
      output/                        # optional future local regenerations, ignored
    neural_networks/                 # original P2 phase-named tools and protocols
      results/{primary,brain,brain_sparse,final,nn_seed42,phase3,phase4}/
      output/                        # preserved local datasets/caches, ignored
      runs/                          # preserved historical checkpoints, ignored
  artifacts/ml/phase3-selected/model.pt  # installed runtime weights, ignored
  tests/
frontend/src/                        # application unchanged; test imports updated
docs/
  architecture/{README.md,RELOCATION.md,phase6/}
  experiments/{README.md,dataset_generation/README.md,neural_networks/}
    neural_networks/phase3/REPORT.md
  ai-interactions/                   # historical records preserved
```

`output/` under dataset_generation is an ignore policy and optional destination,
not an empty directory created by this refactor. Existing experiment/result phase
identifiers, dataset schemas, state maps and model-version strings are unchanged.

## Inventory, exact moves and reference edits

Before moving, inventoried **544 files / 352,076,756 bytes** across original P1/P2,
application, tests, frontend sources, docs and relevant dependency/config files.
This includes tracked P1 fixtures and ignored NN datasets, weights and local cache
files. No dependency directory such as node_modules or the virtual environment
was moved. See [before.json](before.json).

Moved **387 files**: 25 originally under P1 and 362 originally under P2. The
[complete per-file mapping](moves.json) includes sizes and original SHA-256 values;
[RELOCATION.md](../RELOCATION.md) gives prefix mappings and exceptions. Every move
was verified byte-identical immediately before reference edits. The obsolete
`backend/p1/` and `backend/p2/` directories are absent.

Only path/import/CLI/documentation references were then updated. The exact
old/new names of edited pre-existing files are in
[integrity.json](integrity.json), `reference_modified_files`; generated `.pyc`
changes are listed separately by their cache paths. The implementation edits are:

- P1: `fixtures.py` module-relative backend root and usage/module name. The
  benchmark implementation and all reusable P1 algorithms are unchanged.
- P2 tools: `build_dataset.py`, `demo.py`, `gui_examples.py`, `install_model.py`,
  `phase3_data.py`, `phase3_evaluate.py`, `phase3_report.py`, `phase3_train.py`,
  `phase3_verify.py`, `pilot.py`, `plot_learning.py`: moved module imports,
  backend-relative default paths and recorded-path interpretation. Phase 3 report
  output goes under docs using the run name; existing-report guards remain.
- Application: `app/api/ml.py`, `app/ml/presentation.py`, `app/ml/train.py`,
  `app/ml/evaluate.py`: current results, artifact and CLI paths only.
- Tests: `test_ml_phase3.py`, `test_ml_preprocessing.py`, `test_p1_datasets.py`,
  `test_p1_l11.py` and frontend `NeuralNetwork.test.tsx`: imports/fixture paths only.
- Active guides: root README, the relocated experiment READMEs and
  `docs/WEB_INTERFACE.md`; optional NN requirements' relative `-r` target;
  root ignore rule for runtime weights. New dataset-generation ignore rule
  prevents future local output from being accidentally staged.

New files are the `experiments` package marker and recorded-path utility,
architecture/mapping/experiment navigation guides, this evidence directory and
the original Phase 6 request. The AI index receives an appended relocation note;
all previous historical AI content remains intact.

## Responsibility and attribution

P1 retains credit for deterministic generation, numeric state mapping, dense,
sparse and packed representations, shared fixtures and the benchmark. P2 retains
credit for trajectory-label preprocessing, the four-model/three-seed study,
selected hybrid, evaluation, simulator-free inference and optional GUI integration.
Student identifiers remain in original reports, metadata version strings and
test names; they no longer determine experiment package locations.

Human reports are centrally discoverable under [docs/experiments](../../experiments/README.md).
Phase 3's independent human report moved there unchanged. P1's original reports
and Phase 4's report remain alongside their CSV/fixture/screenshot evidence to
preserve bytes and relative links. Machine-readable runtime results stay under
the backend experiments tree. AI records are never rewritten to change old paths.

## Preserved artifact verification

All original files remain accounted for at their mapped locations. All datasets,
checkpoints, frozen protocol/configuration JSON, result files, historical reports,
demonstration inputs and screenshots remain byte-identical. The integrity record
also verifies the historical AI files. No metrics or raw-data contents were edited.
The final exact count and any reference-only edits are in `integrity.json`.

Installed checkpoint:

```text
backend/artifacts/ml/phase3-selected/model.pt
51,621 bytes
SHA-256 b1352f0e2949302bee58a9afa9b759774b30522ef112894086bf7552e55967a4
```

It is the same `celllab.p2.nn.v3` hybrid CNN: 10,497 parameters, seed 42, .60
threshold, Life/Brain known rules, 20×20, fixed N=20. The original selected
training artifact remains separately at
`backend/experiments/neural_networks/runs/phase3/selected/model.pt`.
Runtime loads the installed model first or the relocated historical fallback;
an explicit `CELLLAB_ML_CHECKPOINT` override remains supported. Update any old
local override yourself to point at its mapped location.

The installer checks the same saved digest and was executed successfully against
the existing installed file without changing bytes. Recommend a small versioned
team/release asset with the checksum; no LFS is needed for 51 KB. No release,
upload, staging, commit or push occurred. All **258 relocated generated files**
under NN output/runs and installed artifacts remain ignored; see
[ignore-check.json](ignore-check.json). Delivered P1 fixtures retain their previous
shareable role. No new runtime or test dependency was installed in this phase.

## Actual verification

- Complete backend suite: **250 passed in 67.55 s**.
- Complete frontend suite: **14 passed**, Vitest duration **22.23 s**.
- Explicit TypeScript check: passed.
- Vite production build: passed, **2.69 s**, 34 modules. Output names/sizes match
  Phase 4 (`index-0CqRetc8.js`, 249.04 kB); GUI runtime source was not modified.
- Python `pip check`: no broken requirements; npm dependency tree: consistent.
- `git diff --check`: passed, with only the existing LF/CRLF advisory.
- Twelve CLI `--help` entry points passed. Five existing-experiment guards were
  exercised and refused overwriting the preserved Phase 3 study. All 12 historical
  recorded checkpoint paths resolve and match their stored hashes. See
  [entrypoints.json](entrypoints.json). No reproduction dataset generation,
  training or held-out evaluation was executed.
- Live **installed Edge, headless Playwright**: normal simulator stepping, all six
  curated predictions for both automata with separate exact verification, stale
  clearing, seeded P1 generation, dashboard/learning curves and mobile overflow
  passed, with no browser page errors. See [browser record](browser/browser.json).
  New evidence is separate from all original Phase 4 screenshots/results.
  This is actual automated browser verification, not a manual interactive session.
- Existing inference-isolation tests still pass, including the fresh subprocess
  that loads the optional router and predicts with no `app.engine` import.
- Active documentation links were checked. The only known historical missing
  source is P1's previously absent `P1_REQUIREMENTS.md`; it is documented without
  rewriting the original report or inventing a specification.

An initial ignore-check assertion needed NUL-delimited Git output to handle
quoted cache paths; the corrected complete check confirms all generated files
are ignored. No unresolved implementation/test failure remains.

## Launch and model installation

From repository root, backend terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Frontend terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open http://127.0.0.1:5173 → Neural Network. All existing controls and errors are
unchanged. No retraining or dataset generation is needed to launch. Optional ML
dependency/checkpoint setup is in the relocated NN guide. To install a supplied
verified weight file, from `backend`:

```powershell
..\.venv\Scripts\python.exe -m experiments.neural_networks.install_model C:\path\to\model.pt
```

## Reproduction commands (documented, not executed here)

Use new output locations; never overwrite archived experiments. From `backend`:

```powershell
# P1 generator and shared fixtures; model/simulation algorithms unchanged.
..\.venv\Scripts\python.exe -B -m app.datasets automata/game_of_life.json experiments/dataset_generation/output/demo-reproduction --seed 1101 --trajectories 20 --steps 6 --width 12 --height 10 --densities 0.15 0.35 0.65
..\.venv\Scripts\python.exe -B -m experiments.dataset_generation.fixtures experiments/dataset_generation/output/shared-reproduction
..\.venv\Scripts\python.exe -B -m experiments.dataset_generation.benchmark experiments/dataset_generation/fixtures --output experiments/dataset_generation/output/benchmark-reproduction --repeats 15

# P2 full Phase 3 reproduction into separate run directories.
$env:CELLLAB_P2_RUN='phase3-reproduction'
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_data
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_train
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_evaluate
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_report
..\.venv\Scripts\python.exe -B -m experiments.neural_networks.phase3_verify
Remove-Item Env:CELLLAB_P2_RUN

# Direct selected-model inference, without simulation.
..\.venv\Scripts\python.exe -B -m app.ml.predict artifacts/ml/phase3-selected/model.pt experiments/neural_networks/results/nn_seed42/demo_input.json

# Full verification suite.
..\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=.test-tmp/phase6
```

From `frontend`: `npm.cmd test`, `npm.cmd run typecheck`, `npm.cmd run build`,
`npm.cmd ls --depth=0`. From root: `.venv/Scripts/python.exe -m pip check`,
`git diff --check`. Browser checks reused the moved `browser_check.py` in memory,
redirecting evidence to this report's `browser/` folder without changing the
original examples or Phase 4 result files.

The Phase 3 reproduction retains the existing prerequisite earlier pilot/Phase 2
archives for leakage auditing, as documented in the NN guide. Only GUI launch
requires just the small model and saved results; full reproduction is optional.

## Remaining coordination and risks

There are no old-package import shims. Any external teammate scripts importing
`p1.fixtures` or `p1.benchmark` must adopt the new module names; P4 should update
fixture paths using the mapping. Codec interfaces and fixture contents did not
change. P3 may have documentation links to the old evidence locations and should
use the mapping. No P3/P4 component was reorganized or edited. Existing absent
P3/Q2 integration remains exactly as Phase 4.

Likely merge-conflict areas are experiment imports in shared tests, root README,
`.gitignore`, the AI index, ML API path constants and active application docs.
All prior uncommitted changes remain present; this refactor has not staged them.
Historical path strings intentionally remain in immutable records and archived
reports. Current runtime code contains no old `p1/` or `p2/` path references.
Local absolute environment overrides cannot be migrated automatically; update
them if set. The model still has uncalibrated probabilities and no established
reliable advantage over the proportion baseline; reorganization changes no claims.

## Final accounting

Final integrity verification accounts for all original files: **387 moved**, **374 protected files byte-identical**, **zero missing**. There are **28 existing non-cache files with reference/documentation edits**, listed exactly in [reference-edits.json](reference-edits.json). All **78 checked active documentation links** resolve; historical immutable links use the documented exceptions/mapping. The original AI-index prefix is unchanged, with only the Phase 6 note appended. All 258 relocated generated files are ignored. Consolidated results are in [checks.json](checks.json). No implementation or validation blocker remains; the missing historical P1 specification and external teammate path updates are the documented coordination items.
