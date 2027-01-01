"""Shared, I/O-free generation orchestration for grid and full-state entry points."""
from copy import deepcopy
from typing import Callable, TypeVar

State = TypeVar('State')


def run_steps(initial: State, step: Callable[[State], State], generations: int, retain_history: bool) -> dict:
    current = deepcopy(initial)
    history = [deepcopy(current)] if retain_history else None
    for _ in range(generations):
        current = step(current)
        if history is not None:
            history.append(deepcopy(current))
    return {'final_state': current, 'history': history}
