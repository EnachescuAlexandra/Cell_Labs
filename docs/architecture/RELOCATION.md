# Phase 6 old-path to new-path mapping

All paths here are relative to the repository root. Prefix mappings apply to
every descendant except the explicit overrides below. The exact inventory of
387 moved files, sizes and original SHA-256 values is [moves.json](phase6/moves.json).
The pre-refactor source/documentation/artifact inventory is [before.json](phase6/before.json).

| Original | Current |
|---|---|
| `backend/p1/` | `backend/experiments/dataset_generation/` |
| `backend/p2/` | `backend/experiments/neural_networks/` |
| `backend/p2/artifacts/` | `backend/artifacts/ml/` |
| `backend/p2/results/phase3/REPORT.md` | `docs/experiments/neural_networks/phase3/REPORT.md` |
| Python `p1.fixtures`, `p1.benchmark` | `experiments.dataset_generation.fixtures`, `experiments.dataset_generation.benchmark` |
| Python `p2.<tool>` | `experiments.neural_networks.<tool>` |

Examples:

- `backend/p1/demo/metadata.json` → `backend/experiments/dataset_generation/demo/metadata.json`.
- `backend/p1/fixtures/brain/` → `backend/experiments/dataset_generation/fixtures/brain/`.
- `backend/p2/results/brain/counts.csv` → `backend/experiments/neural_networks/results/brain/counts.csv`.
- `backend/p2/output/final/` → `backend/experiments/neural_networks/output/final/`.
- `backend/p2/runs/phase3/selected/model.pt` → `backend/experiments/neural_networks/runs/phase3/selected/model.pt`.
- `backend/p2/artifacts/phase3-selected/model.pt` → `backend/artifacts/ml/phase3-selected/model.pt`.

No runtime application package moved: `app/engine`, `app/datasets`,
`app/representation`, `app/ml`, `app/api` retain their responsibilities.
No test module was renamed. Original P1/P2 attribution remains in guides,
reports, test names and immutable artifact version identifiers.

## Historical records and report placement

All historical machine-readable records and AI interaction records retain their
original bytes, including old recorded command strings, provenance and file
hashes. Translate those old locations using this table. Current reproduction
instructions use the new paths. Do not edit frozen protocol JSON merely to
rename a path; its recorded digest is part of the scientific provenance.

The independent Phase 3 human report moved into `docs/experiments`. P1's benchmark
and traceability reports remain with their demo/fixture/CSV links, and the Phase 4
report remains with its screenshots and browser JSON. The documentation experiment
index links them centrally. This preserves report bytes and relative evidence
links without duplicating datasets, weights or runtime results under `docs/`.

The P1 historical traceability report already linked a missing root
`P1_REQUIREMENTS.md` before relocation. That original source document is not
present in this checkout. The report is kept verbatim; its missing specification
link and historical embedded paths are documented rather than invented or rewritten.

AI records also contain historical local paths. They are historical records,
not current execution instructions. The Phase 5 cancellation remains recorded;
none of its implementation or datasets are reintroduced.

## Working directories and model discovery

Run Python modules from `backend` using `python -m experiments...`. P1's fixture
tools find the unchanged automaton definitions relative to their modules.
Current experiment CLIs default to `experiments/neural_networks/...` relative
to the documented `backend` working directory. Runtime model/report discovery
uses module-relative absolute paths and works regardless of process cwd.

`CELLLAB_ML_CHECKPOINT` still accepts an explicit checkpoint file. If you have
an old local environment override, update it to the new location. Default
discovery prefers `backend/artifacts/ml/phase3-selected/model.pt`, then the
relocated historical selected checkpoint. The checksum and model contract stay
unchanged. No old `p1`/`p2` import packages are retained.
