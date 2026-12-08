# P4 — measured compression results

- `benchmark.csv`: 70 codec × scenario rows from the exact P1 fixture corpus, 2 repeats for timing medians.
- Rerun from `backend/` with `python -m app.compression benchmark --output experiments/compression/benchmark_local.csv --repeats 2`.
- All methods decode losslessly; byte sizes include full `.clp4` container and metadata. Timestamps/CPU data are local and variable.
- No compressed file is needed by the simulation engine. `.clp4` exports are a separate portable P4 artifact and do not overwrite saved runs.
