"""WP-B router. Mount after removing matching legacy handlers from the shell."""
import json
from pathlib import Path
from typing import Callable

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.engine.dispatch import ExecutionState, ReferenceStrategy, initial_state, run_state
from app.engine.runner import ExperimentConfig, run_simulation
from app.models.automaton import AutomatonDefinition
from app.models.ir import IRDefinition, StrictModel, normalize_legacy
from app.models.execution_state import Cell
from app.validators.validation_service import validate_configuration

AUTOMATA = Path(__file__).resolve().parents[2] / "automata"
LEGACY_IDS = ("game_of_life", "brians_brain", "forest_fire", "cyclic_automaton", "crystal_growth")
IR_IDS = ("rule_30", "sir_deterministic", "forest_fire_stochastic", "voter", "sandpile", "diffusion", "langtons_ant")


class Configuration(StrictModel):
    automaton: AutomatonDefinition
    initial_state: list[list[str]]
    experiment: ExperimentConfig = Field(default_factory=ExperimentConfig)


class StateRequest(StrictModel):
    automaton: IRDefinition
    state: ExecutionState
    generations: int = Field(default=1, ge=1, le=10000)
    retain_history: bool = False


class InitialRequest(StrictModel):
    automaton: IRDefinition
    initial_state: list[list[Cell]]


def checked(config):
    result = validate_configuration(config.automaton, config.initial_state)
    if not result["valid"]:
        raise HTTPException(422, result["errors"])
    return config


def builtin(identifier):
    if identifier not in LEGACY_IDS:
        raise HTTPException(404, "Automaton not found.")
    return checked(Configuration.model_validate(json.loads((AUTOMATA / f"{identifier}.json").read_text(encoding="utf-8"))))


def execute(config):
    checked(config)
    return {**config.model_dump(), **run_simulation(config.initial_state, config.automaton, config.experiment)}


def create_router(validate_state: Callable[[IRDefinition, ExecutionState], None] | None = None):
    """C's validator raises ValueError on rejection. Missing adapter blocks v2 execution."""
    router = APIRouter(prefix="/api")

    @router.get("/automata")
    def catalog():
        return [{"id": key, **builtin(key).automaton.model_dump(exclude={"rules"})} for key in LEGACY_IDS]

    @router.get("/automata/{identifier}")
    def load(identifier: str):
        return builtin(identifier)

    @router.post("/configurations/validate")
    def validate(config: Configuration):
        return checked(config)

    @router.post("/simulations/run")
    def run(config: Configuration):
        return execute(config)

    @router.post("/simulations/next")
    def next_step(config: Configuration):
        return execute(config.model_copy(update={"experiment": ExperimentConfig(retain_history=config.experiment.retain_history)}))

    @router.post("/simulations/run-all")
    def run_all():
        return [execute(builtin(key).model_copy(update={"experiment": ExperimentConfig()})) for key in LEGACY_IDS[:4]]

    @router.get("/v2/simulations/capabilities")
    def capabilities():
        return {**ReferenceStrategy().capabilities(), "validation_available": validate_state is not None}

    @router.get("/v2/automata/{identifier}")
    def load_ir(identifier: str):
        if identifier in LEGACY_IDS:
            config = builtin(identifier)
            return {"automaton": normalize_legacy(config.automaton).model_dump(by_alias=True),
                    "initial_state": config.initial_state}
        if identifier not in IR_IDS:
            raise HTTPException(404, "Automaton not found.")
        return json.loads((AUTOMATA / "ir" / f"{identifier}.json").read_text(encoding="utf-8"))

    @router.get("/v2/automata")
    def catalog_ir():
        return [{"id": key, "name": load_ir(key)["automaton"]["name"]} for key in (*LEGACY_IDS, *IR_IDS)]

    @router.post("/v2/simulations/init")
    def initialize(request: InitialRequest):
        if validate_state is None:
            raise HTTPException(503, "Full-state semantic validator adapter is pending integration with C.")
        try:
            state = initial_state(request.initial_state, request.automaton)
            validate_state(request.automaton, state)
            return state
        except ValueError:
            raise HTTPException(422, "Initial state validation failed.") from None

    def execute_state(request):
        if validate_state is None:
            raise HTTPException(503, "Full-state semantic validator adapter is pending integration with C.")
        try:
            validate_state(request.automaton, request.state)
            return run_state(request.state, request.automaton, request.generations, request.retain_history)
        except ValueError:
            raise HTTPException(422, "State validation or execution failed.") from None

    @router.post("/v2/simulations/run")
    def run_full(request: StateRequest):
        return execute_state(request)

    @router.post("/v2/simulations/next")
    def step_full(request: StateRequest):
        return execute_state(request.model_copy(update={"generations": 1}))

    return router


router = create_router()
