# CellLab — P4 in the main React application

The P4 Compression Lab is now a **fourth tab** in the existing React dashboard:
Simulation | Neural Network | Questions Q1–Q5 | Compression P4.

## Run (only two processes, as before)

From the repository root, with the Python virtual environment already installed:

```powershell
cd backend
python -m uvicorn app.api.main:app --reload --host 127.0.0.1 --port 8000
```

In another PyCharm terminal, from the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Then open `http://127.0.0.1:5173/`, click **Compression P4**. There is **no need for port 8001**.

## What the tab does

- **Current simulation**: uses the automaton already selected in Simulation; by default it starts from G0. Tick **Start from viewed G...** to use the current displayed grid as the starting configuration.
- **P1 benchmark cases**: uses the team's 10 existing history fixtures; you can scrub through generations.
- **Upload JSON**: loads an existing automaton definition or saved experiment and recomputes/checks its history.
- **Compare**: benchmarks all seven codecs, verifies exact round trips and shows sizes and timings.
- **Export**: downloads a versioned `.clp4` archive for the selected codec.
- **Import**: accepts a `.clp4` file, verifies SHA-256 integrity and recovers its final frame.
- **P1 representations**: displays dense, sparse and packed sizes from the original P1 code; those files are reused, not replaced.

## What was changed (minimal integration)

Only two previously existing application source files have been modified:

1. `backend/app/api/main.py` — imports and mounts the already-existing P4 FastAPI app under `/api/compression`. No other route or engine logic was changed.
2. `frontend/src/App.tsx` — adds a fourth navigation button and renders `CompressionLab` in the same page.

New files:

- `frontend/src/compression/CompressionLab.tsx`
- `frontend/src/compression/compression.css`
- `frontend/src/compression/CompressionLab.test.tsx`
- `backend/tests/test_p4_integration.py`
- `docs/P4_INTEGRATION.md`

Everything else from the existing P1/P2/P3 project and the previously provided P4 module is unchanged.

## API routes

The P4 standalone FastAPI app remains usable for development on port 8001, but the normal application uses its mounted endpoints on port 8000:

- `GET /api/compression/api/examples`
- `GET /api/compression/api/example/{name}`
- `POST /api/compression/api/compare`
- `POST /api/compression/api/compare-record`
- `GET /api/compression/api/download/{name}/{codec}`
- `POST /api/compression/api/download-record`
- `POST /api/compression/api/import`

The P4 sub-app has its own interactive API documentation at `http://127.0.0.1:8000/api/compression/docs`.

## Tests

```powershell
cd backend
python -m pytest -q tests/test_p4_integration.py tests/test_p4_compression.py
```

For the frontend (in `frontend/`):

```powershell
npm run typecheck
npm test
npm run build
```
