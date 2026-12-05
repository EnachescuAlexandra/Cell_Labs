# Neural network experiments — original P2 contribution

The tool package is `backend/experiments/neural_networks/`. Reusable code remains
in `backend/app/ml/`; API and GUI behavior remain the validated Phase 4 scope.

| Purpose | Current experiment locations |
|---|---|
| Phase 1 exploratory pilots | `pilot.py`, `summarize.py`; `results/{primary,brain,brain_sparse,overview.json}`; ignored `output/{primary,brain,brain_sparse}` |
| Phase 2 initial CNN | `build_dataset.py`, `plot_learning.py`, `demo.py`; `results/final`, `results/nn_seed42`; ignored `output/final`, `runs/seed42` |
| Phase 3 controlled study | `phase3_{data,train,evaluate,report,verify}.py`; frozen `phase3*protocol.json`; `results/phase3`; ignored `output/phase3`, `runs/phase3` |
| Phase 4 GUI integration evidence | `browser_check.py`, `install_model.py`, `gui_examples.py`; `gui_examples.json`; `results/phase4` |
| Installed runtime checkpoint | `backend/artifacts/ml/phase3-selected/model.pt`, separate from all training runs |
| Phase 5 | Discontinued; cancellation record remains under `docs/ai-interactions/` only |

The original phase names are preserved. No additional per-phase code nesting is
needed: scripts have descriptive names and frozen results already have phase
directories. Frozen protocol/configuration JSON stays next to the tools and is
not edited to rename historical provenance. `requirements.txt` adds optional
Torch to the existing backend requirements; plotting is optional separately.

See the [full experiment guide](../../../backend/experiments/neural_networks/README.md),
[Phase 3 report](phase3/REPORT.md), and
[Phase 4 report](../../../backend/experiments/neural_networks/results/phase4/REPORT.md).
