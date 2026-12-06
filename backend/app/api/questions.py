"""Routes for Q1-Q5."""
from typing import Any, Callable

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.analysis import (
    AnalysisError, analyze, q1_state_after, q2_stable, q3_occurs, q4_count, q5_cycle,
)
from app.models.automaton import AutomatonDefinition

MAX_STEPS = 5000        # keeps a single request from running too long
MAX_GENERATIONS = 10**9  # a large N only works once we find the cycle
Grid = list[list[str]]

QUESTIONS = [
    {"id": "q1", "text": "What is the state after N iterations?"},
    {"id": "q2", "text": "When does the system reach a stable state? (no changes will occur in future generations)"},
    {"id": "q3", "text": "Does a particular configuration ever occur?"},
    {"id": "q4", "text": "How many cells of type X exist after N iterations?"},
    {"id": "q5", "text": "Does the simulation enter a cycle? (a repeating sequence of states)"},
]

router = APIRouter(prefix="/api/questions", tags=["Questions Q1-Q5"])


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    automaton: AutomatonDefinition
    initial_state: Grid
    max_steps: int = Field(default=1000, ge=0, le=MAX_STEPS)


class AnalyzeRequest(SearchRequest):
    target: Grid | None = None


class TargetRequest(SearchRequest):
    target: Grid


class StateAfterRequest(SearchRequest):
    generations: int = Field(ge=0, le=MAX_GENERATIONS)


class CountRequest(StateAfterRequest):
    state: str = Field(min_length=1)


def answered(work: Callable[[], Any]) -> dict:
    try:
        return work().to_dict()
    except AnalysisError as error:
        raise HTTPException(422, detail=error.errors) from None
    except ValueError as error:  # e.g. conflicting rules, raised by the engine
        raise HTTPException(422, detail=str(error)) from None


@router.get("")
def questions():
    return {"questions": QUESTIONS, "max_steps": MAX_STEPS, "max_generations": MAX_GENERATIONS,
            "statuses": ["FOUND", "PROVEN_NO", "UNKNOWN"]}


@router.post("/analyze")
def common_analysis(body: AnalyzeRequest):
    return answered(lambda: analyze(body.automaton, body.initial_state, body.max_steps, body.target))


@router.post("/q1")
def state_after(body: StateAfterRequest):
    return answered(lambda: q1_state_after(body.automaton, body.initial_state, body.generations, body.max_steps))


@router.post("/q2")
def stable(body: SearchRequest):
    return answered(lambda: q2_stable(body.automaton, body.initial_state, body.max_steps))


@router.post("/q3")
def occurs(body: TargetRequest):
    return answered(lambda: q3_occurs(body.automaton, body.initial_state, body.target, body.max_steps))


@router.post("/q4")
def count(body: CountRequest):
    return answered(lambda: q4_count(body.automaton, body.initial_state, body.generations,
                                     body.state, body.max_steps))


@router.post("/q5")
def cycle(body: SearchRequest):
    return answered(lambda: q5_cycle(body.automaton, body.initial_state, body.max_steps))
