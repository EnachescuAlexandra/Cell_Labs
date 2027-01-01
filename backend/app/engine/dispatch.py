"""Feature-based reference strategy for categorical cellular automata."""
from copy import deepcopy
import operator
import random
from typing import Protocol

from pydantic import Field

from app.models.ir import (
    BooleanExpr, CountCond, IRDefinition, PatternCond, Quantifier, SelfCond, StrictModel,
)


class ExecutionState(StrictModel):
    grid: list[list[str]]
    rng_state: list | None = None
    schedule_position: int = Field(default=0, ge=0)


class Strategy(Protocol):
    def step(self, state: ExecutionState, definition: IRDefinition) -> ExecutionState: ...
    def capabilities(self) -> dict: ...


COMPARISONS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
               "<=": operator.le, ">": operator.gt, ">=": operator.ge}


def coordinates(row, col, definition):
    """Offsets retain multiplicity on a torus, excluding mapped self."""
    radius = definition.radius
    rows = range(-radius, radius + 1) if definition.topology == "grid2d" else [0]
    for dr in rows:
        for dc in range(-radius, radius + 1):
            if (dr, dc) == (0, 0):
                continue
            if definition.neighborhood == "von_neumann" and abs(dr) + abs(dc) > radius:
                continue
            nr, nc = row + dr, col + dc
            if definition.boundary == "toroidal":
                nr, nc = nr % definition.height, nc % definition.width
            if 0 <= nr < definition.height and 0 <= nc < definition.width and (nr, nc) != (row, col):
                yield nr, nc


def evaluate(expr, grid, row, col, definition):
    if expr is None:
        return True
    if isinstance(expr, BooleanExpr):
        values = [evaluate(child, grid, row, col, definition) for child in expr.args]
        if expr.kind == "not":
            return not values[0]
        return all(values) if expr.kind == "and" else any(values)
    if isinstance(expr, SelfCond):
        return COMPARISONS[expr.op](grid[row][col], expr.value)
    if isinstance(expr, PatternCond):
        for cell in expr.cells:
            nr, nc = row + cell.row, col + cell.col
            if definition.boundary == "toroidal":
                nr, nc = nr % definition.height, nc % definition.width
            value = definition.pattern_padding
            if 0 <= nr < definition.height and 0 <= nc < definition.width:
                value = grid[nr][nc]
            if value != cell.value:
                return False
        return True
    neighbors = [grid[r][c] for r, c in coordinates(row, col, definition)]
    count = neighbors.count(expr.state)
    if isinstance(expr, CountCond):
        return COMPARISONS[expr.op](count, expr.value)
    if isinstance(expr, Quantifier):
        if expr.mode == "all":
            return count == len(neighbors)
        if expr.mode == "none":
            return count == 0
        comparison = {"at_least": operator.ge, "exactly": operator.eq, "at_most": operator.le}
        return comparison[expr.mode](count, expr.value)
    raise ValueError("Unsupported expression")


class ReferenceStrategy:
    def capabilities(self):
        return {"topologies": ["grid2d", "line1d"],
                "policies": ["synchronous", "async_scan", "async_random"],
                "actions": ["set_state"], "seeded": True,
                "numeric": False, "agents": False}

    def step(self, state, definition):
        definition = IRDefinition.model_validate(definition.model_dump(by_alias=True))
        state = ExecutionState.model_validate(state.model_dump())
        if len(state.grid) != definition.height or any(len(row) != definition.width for row in state.grid):
            raise ValueError("Grid dimensions do not match definition")
        if any(value not in definition.states for row in state.grid for value in row):
            raise ValueError("Grid contains undeclared states")
        rng = random.Random(definition.rng.seed if definition.rng else 0)
        if state.rng_state is not None:
            try:
                version, internal, gaussian = state.rng_state
                rng.setstate((version, tuple(internal), gaussian))
            except (TypeError, ValueError, OverflowError):
                raise ValueError("Invalid RNG state") from None
        grid = deepcopy(state.grid)
        source = state.grid if definition.update_policy == "synchronous" else grid
        cells = [(r, c) for r in range(definition.height) for c in range(definition.width)]
        if definition.update_policy == "async_random":
            rng.shuffle(cells)
        for row, col in cells:
            matches = [rule for rule in definition.rules
                       if (rule.from_state is None or rule.from_state == source[row][col])
                       and evaluate(rule.when, source, row, col, definition)]
            eligible = [rule for rule in matches if rule.probability == 1 or rng.random() < rule.probability]
            if not eligible:
                continue
            priority = max(rule.priority for rule in eligible)
            destinations = {rule.actions[-1].to for rule in eligible if rule.priority == priority}
            if len(destinations) != 1:
                raise ValueError(f"Conflicting transitions at ({row}, {col})")
            grid[row][col] = destinations.pop()
        rng_state = None
        if definition.rng is not None:
            version, internal, gaussian = rng.getstate()
            rng_state = [version, list(internal), gaussian]
        return ExecutionState(grid=grid, rng_state=rng_state, schedule_position=state.schedule_position + 1)


def step_state(state: ExecutionState, definition: IRDefinition) -> ExecutionState:
    return ReferenceStrategy().step(state, definition)


def run_state(state: ExecutionState, definition: IRDefinition, generations=1, retain_history=False):
    if type(generations) is not int or not 1 <= generations <= 10000:
        raise ValueError("generations must be an integer in [1, 10000]")
    current = state.model_copy(deep=True)
    history = [current.model_copy(deep=True)] if retain_history else None
    for _ in range(generations):
        current = step_state(current, definition)
        if history is not None:
            history.append(current.model_copy(deep=True))
    return {"final_state": current, "history": history}
