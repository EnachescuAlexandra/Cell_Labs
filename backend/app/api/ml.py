"""Optional P2 router. Importing the router requires neither Torch nor the engine."""
import hashlib
import os
from pathlib import Path
from threading import Lock
from typing import Annotated

import numpy as np
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.ml.contract import definition_hash
from app.ml.presentation import BACKEND, REPORT, experimental_results, model_description, read_json
from app.models.automaton import AutomatonDefinition
from app.representation.mapping import numeric_grid

router = APIRouter(prefix='/api/ml', tags=['Neural network'])
Row = Annotated[list[StrictInt], Field(min_length=20, max_length=20)]


class MLInput(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    automaton: str = Field(max_length=50)
    grid: list[Row] = Field(min_length=20, max_length=20)
    definition: AutomatonDefinition | None = None
    horizon: StrictInt = 20


class InitialInput(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    automaton: str = Field(max_length=50)
    seed: int = Field(default=2026, ge=0, le=2**32-1)
    activity: float = Field(default=.05, ge=0, le=1)


class MLRuntime:
    """One cached, checksum-verified model per app; cache failures until file changes/restart."""
    def __init__(self, checkpoint: Path | None = None, report: Path = REPORT):
        packaged = BACKEND / 'artifacts/ml/phase3-selected/model.pt'
        legacy = BACKEND / 'experiments/neural_networks/runs/phase3/selected/model.pt'
        self.checkpoint = checkpoint or Path(os.environ.get('CELLLAB_ML_CHECKPOINT',
                                            str(packaged if packaged.exists() or not legacy.exists() else legacy)))
        self.report = report
        self.lock = Lock()
        self.service = None
        self.signature = object()
        self.failure = None

    def _load_service(self):
        # Optional imports stay on this path. No inference-time simulator import.
        import torch
        from app.ml.service import PredictionService
        torch.set_num_threads(2)
        expected = read_json(self.report / 'evaluation.json')['selected_checkpoint']['sha256']
        if hashlib.sha256(self.checkpoint.read_bytes()).hexdigest() != expected:
            raise ValueError('Checkpoint differs from the frozen Phase 3 selection.')
        return PredictionService(self.checkpoint)

    def get_service(self):
        try:
            stat = self.checkpoint.stat()
            signature = (stat.st_mtime_ns, stat.st_size)
        except OSError:
            signature = None
        with self.lock:
            if signature != self.signature:
                self.signature, self.service, self.failure = signature, None, None
                try:
                    if signature is None:
                        raise FileNotFoundError('Selected checkpoint is missing. Supply the verified Phase 3 model file.')
                    self.service = self._load_service()
                except ImportError:
                    self.failure = 'Optional ML dependencies are unavailable. Install P2 requirements and restart the backend.'
                except (OSError, ValueError, RuntimeError, KeyError) as error:
                    self.failure = str(error)
            if self.service is None:
                raise HTTPException(503, self.failure or 'The optional neural network is unavailable.')
            return self.service


def runtime(request: Request) -> MLRuntime:
    # Container creation is cheap; expensive model loading is lock-protected inside it.
    if not hasattr(request.app.state, 'ml_runtime'):
        request.app.state.ml_runtime = MLRuntime()
    return request.app.state.ml_runtime


def checked_input(body: MLInput, model: MLRuntime):
    try:
        description = model_description(model.report)
        if body.automaton not in description['definitions']:
            raise ValueError('Unsupported automaton. This model supports only Life and Brian\'s Brain.')
        if body.horizon != 20:
            raise ValueError('Unsupported horizon. This trained model requires N=20.')
        expected = description['definitions'][body.automaton]
        definition = body.definition.model_dump(by_alias=True) if body.definition is not None else expected
        if definition_hash(definition) != description['definition_hashes'][body.automaton]:
            raise ValueError('Incompatible automaton rules, dimensions or state mapping. Use the supported 20x20 definition.')
        grid = numeric_grid(np.asarray(body.grid), len(expected['states']))
        return grid, definition
    except (ValueError, KeyError) as error:
        raise HTTPException(422, str(error)) from None
    except OSError:
        raise HTTPException(503, 'Saved ML model metadata is unavailable.') from None


@router.get('/capabilities')
def capabilities(request: Request):
    model = runtime(request)
    try:
        description = model_description(model.report)
    except (OSError, ValueError, KeyError):
        return dict(model_available=False, unavailable_reason='Saved ML metadata is missing or unreadable.')
    try:
        model.get_service()
        return {**description, 'model_available': True, 'unavailable_reason': None}
    except HTTPException as error:
        return {**description, 'model_available': False, 'unavailable_reason': error.detail}


@router.post('/predict')
def predict(body: MLInput, request: Request):
    model = runtime(request)
    grid, definition = checked_input(body, model)
    try:
        return model.get_service().predict(grid, body.automaton, definition, body.horizon)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None


@router.post('/verify')
def verify(body: MLInput, request: Request):
    grid, definition = checked_input(body, runtime(request))
    from app.ml.verification import verify_initial_grid
    return verify_initial_grid(grid, AutomatonDefinition.model_validate(definition))


@router.post('/compatibility')
def compatibility(body: MLInput, request: Request):
    checked_input(body, runtime(request))
    return dict(compatible=True, horizon=20)


@router.post('/initial')
def initial(body: InitialInput, request: Request):
    model = runtime(request)
    try:
        definition = model_description(model.report)['definitions'][body.automaton]
    except KeyError:
        raise HTTPException(422, 'Unsupported automaton.') from None
    except (OSError, ValueError):
        raise HTTPException(503, 'Saved model definitions unavailable.') from None
    from app.datasets.generation import initial_grid
    from app.representation.mapping import StateMap
    automaton = AutomatonDefinition.model_validate(definition)
    q = body.activity
    symbols = initial_grid(automaton, body.seed, [1-q] + [q/(len(automaton.states)-1)]*(len(automaton.states)-1))
    return dict(grid=StateMap(automaton.states).encode(symbols).tolist(), definition=definition,
                automaton=body.automaton, seed=body.seed, activity=q)


@router.get('/examples')
def examples():
    try:
        return read_json(BACKEND / 'experiments/neural_networks/gui_examples.json')
    except (OSError, ValueError):
        raise HTTPException(503, 'Curated demonstration examples are unavailable.') from None


@router.get('/results')
def results(request: Request):
    try:
        return experimental_results(runtime(request).report)
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, 'Saved experimental results are missing or unreadable.') from None


@router.get('/results/curves')
def curves(request: Request):
    path = runtime(request).report / 'learning_curves.png'
    if not path.is_file():
        raise HTTPException(404, 'Saved learning curves unavailable.')
    return FileResponse(path, media_type='image/png')
