"""Standalone P4 web dashboard. Run from backend: python -m uvicorn app.compression.web:app --port 8001

This intentionally does not import/change the original FastAPI app or modify React routes.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field
import numpy as np

from app.engine.runner import ExperimentConfig, run_simulation
from app.models.automaton import AutomatonDefinition
from app.representation.mapping import StateMap
from app.validators.validation_service import validate_configuration
from .benchmark import benchmark_history, p1_footprints
from .core import CODECS, CompressionError, compress_history, decompress_history
from .examples import examples, example_info, named_example

app = FastAPI(title="CellLab P4 Compression Lab", version="1.0")
WEB_ROOT = Path(__file__).with_name("web_assets")
MAX_IMPORT_BYTES = 8_000_000


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    case: str = "blinker"
    repeats: int = Field(default=1, ge=1, le=5)
    keyframe_interval: int = Field(default=20, ge=1, le=10000)


class JsonExperiment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    record: dict
    generations: int = Field(default=5, ge=0, le=200)
    codec: str = "delta_ref"
    keyframe_interval: int = Field(default=20, ge=1, le=10000)


def _get(name: str):
    try:
        return named_example(name)
    except ValueError as exc:
        raise HTTPException(404, detail=str(exc)) from exc


def _handle_error(exc: Exception):
    if isinstance(exc, (ValueError, CompressionError)):
        raise HTTPException(422, detail=str(exc)) from exc
    raise exc


def _record_frames(request: JsonExperiment):
    data = request.record
    if not isinstance(data, dict):
        raise CompressionError("expected a JSON object")
    definition = AutomatonDefinition.model_validate(data.get("automaton"))
    initial = data.get("initial_state")
    validation = validate_configuration(definition, initial)
    if not validation["valid"]:
        raise CompressionError(f"invalid automaton/initial_state: {validation['errors']}")
    provided = data.get("history")
    config = data.get("experiment", {})
    generations = request.generations
    if provided is not None:
        if not isinstance(provided, list) or not provided:
            raise CompressionError("history must be a nonempty array")
        generations = len(provided) - 1
    elif isinstance(config, dict) and "generations" in config and data.get("final_state") is not None:
        generations = config["generations"]
    if type(generations) is not int or not 0 <= generations <= 200:
        raise CompressionError("experiment generations must be within [0,200]")
    if (generations + 1) * definition.height * definition.width > 2_000_000:
        raise CompressionError("history is too large for the standalone demo")
    # The existing runner accepts N>=1; preserve G0 only for N=0.
    if generations:
        result = run_simulation(initial, definition,
                                ExperimentConfig(generations=generations, retain_history=True))
        frames = result["history"]
    else:
        frames = [initial]
    if provided is not None and provided != frames:
        raise CompressionError("uploaded history does not match the automaton's transitions")
    if data.get("final_state") is not None and data["final_state"] != frames[-1]:
        raise CompressionError("saved final_state is inconsistent with the simulation")
    mapping = StateMap(definition.states)
    grid = np.stack([mapping.encode(frame) for frame in frames])
    return definition, grid


@app.get("/")
def home():
    return FileResponse(WEB_ROOT / "index.html", media_type="text/html")


@app.get("/api/health")
def health():
    return {"status": "ok", "source": "standalone P4 extension", "codecs": list(CODECS)}


@app.get("/api/examples")
def all_examples():
    return [{"name": name, "automaton": definition.name, "frames": len(frames),
             "shape": list(frames.shape[1:]), "state_count": len(definition.states)}
            for name, (definition, frames) in examples().items()]


@app.get("/api/example/{name}")
def get_example(name: str, generation: int = 0):
    definition, frames = _get(name)
    if not 0 <= generation < len(frames):
        raise HTTPException(422, detail="generation outside example history")
    info = example_info(name)
    info.update({"generation": generation, "grid": frames[generation].tolist()})
    return info


@app.post("/api/compare")
def compare(request: Selection):
    definition, frames = _get(request.case)
    rows = benchmark_history(frames, definition.states, name=definition.name,
                             repeats=request.repeats, keyframe_interval=request.keyframe_interval)
    return {"example": example_info(request.case), "results": rows,
            "p1_representations": p1_footprints(frames, definition.states, name=definition.name),
            "notes": "P4 sizes include entire CLP4 header and compressed bytes; P1 sizes follow its independent header+buffer format."}


@app.get("/api/download/{name}/{codec}")
def download(name: str, codec: str, keyframe_interval: int = 20):
    definition, frames = _get(name)
    try:
        data = compress_history(frames, definition.states, codec=codec, automaton=definition.name,
                                keyframe_interval=keyframe_interval)
    except ValueError as exc:
        _handle_error(exc)
    return Response(content=data, media_type="application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{name}_{codec}.clp4"'})


@app.post("/api/import")
async def imported(request: Request):
    data = await request.body()
    if len(data) > MAX_IMPORT_BYTES:
        raise HTTPException(413, detail="archive exceeds the 8 MB demo limit")
    try:
        decoded = decompress_history(data)
    except ValueError as exc:
        _handle_error(exc)
    return {"verified": True, "codec": decoded.codec, "automaton": decoded.automaton,
            "states": decoded.states, "frames": len(decoded.frames),
            "shape": list(decoded.frames.shape[1:]), "first": decoded.frames[0].tolist(),
            "last": decoded.frames[-1].tolist()}


@app.post("/api/compare-record")
def compare_record(request: JsonExperiment):
    try:
        definition, frames = _record_frames(request)
        rows = benchmark_history(frames, definition.states, name=definition.name, repeats=1,
                                 keyframe_interval=request.keyframe_interval)
        return {"example": {"name": "custom JSON", "automaton": definition.name,
                            "frames": len(frames), "shape": list(frames.shape[1:]),
                            "states": list(definition.states), "first": frames[0].tolist(),
                            "last": frames[-1].tolist()},
                "results": rows,
                "p1_representations": p1_footprints(frames, definition.states, name=definition.name),
                "verified": True}
    except ValueError as exc:
        _handle_error(exc)


@app.post("/api/download-record")
def download_record(request: JsonExperiment):
    try:
        definition, frames = _record_frames(request)
        archive = compress_history(frames, definition.states, codec=request.codec,
                                   automaton=definition.name,
                                   keyframe_interval=request.keyframe_interval)
        # Do not publish a file unless its round-trip has been verified.
        assert np.array_equal(decompress_history(archive).frames, frames)
    except ValueError as exc:
        _handle_error(exc)
    return Response(content=archive, media_type="application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="custom_{request.codec}.clp4"'})
