"""Shared analyzer for Q1-Q5.

We step with next_generation until a state repeats. If G(j) == G(i), the
system loops from generation i with period j - i. If max_steps runs out
first, the answer is UNKNOWN.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any

from app.engine.simulator import next_generation
from app.models.automaton import AutomatonDefinition
from app.validators.automaton_validator import validate_initial_state
from app.validators.validation_service import validate_configuration

Grid = list[list[str]]
Key = bytes | tuple[int, ...]


class Status(str, Enum):
    FOUND = "FOUND"            # seen in the simulation
    PROVEN_NO = "PROVEN_NO"    # the cycle closed, so it can't happen
    UNKNOWN = "UNKNOWN"        # hit max_steps, no answer yet


class AnalysisError(ValueError):
    """Invalid input. errors use the same {field, message} format as the validator."""

    def __init__(self, errors: list[dict[str, str]]):
        self.errors = errors
        super().__init__("; ".join(f"{e['field']}: {e['message']}" for e in errors))


class GridCodec:
    """Converts a grid to bytes (one state index per cell) and back."""

    def __init__(self, definition: AutomatonDefinition):
        self.states = list(definition.states)
        self.index = {state: i for i, state in enumerate(self.states)}
        self.width = definition.width
        self.compact = len(self.states) <= 256

    def encode(self, grid: Grid) -> Key:
        flat = [self.index[cell] for row in grid for cell in row]
        return bytes(flat) if self.compact else tuple(flat)

    def decode(self, key: Key) -> Grid:
        w = self.width
        return [[self.states[v] for v in key[r * w:(r + 1) * w]]
                for r in range(len(key) // w)]

    def counts(self, key: Key) -> dict[str, int]:
        values = list(key)
        return {state: values.count(i) for i, state in enumerate(self.states)}


@dataclass(frozen=True)
class Trajectory:
    """Computed generations (all distinct) and the cycle, if found."""

    keys: list[Key]
    first_seen: dict[Key, int]
    cycle_start: int | None
    cycle_length: int | None
    steps_computed: int
    max_steps: int

    @property
    def closed(self) -> bool:
        return self.cycle_start is not None

    def key_at(self, generation: int) -> Key | None:
        """Key of G(generation). Jumps ahead through the cycle if we have one."""
        if generation < len(self.keys):
            return self.keys[generation]
        if not self.closed:
            return None
        offset = (generation - self.cycle_start) % self.cycle_length
        return self.keys[self.cycle_start + offset]


@dataclass(frozen=True)
class Analysis:
    """Result of analyze().

    With a target, status/generation describe the target (Q3); without one,
    the cycle (Q5). Q2 is always in stable_status/stable_generation.
    """

    subject: str                    # "target" or "cycle"
    status: Status
    generation: int | None
    cycle_start: int | None
    cycle_length: int | None
    stable_status: Status
    stable_generation: int | None
    steps_computed: int             # number of next_generation calls
    max_steps: int
    limit_reached: bool             # stopped at max_steps without a repeat

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        data["stable_status"] = self.stable_status.value
        return data


def check_steps(value: int, name: str = "max_steps") -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise AnalysisError([{"field": name, "message": "Must be a non-negative integer."}])
    return value


def prepare(definition: AutomatonDefinition | dict, grid: Grid,
            target: Grid | None = None) -> AutomatonDefinition:
    """Checks the configuration and target with the existing validators."""
    validation = validate_configuration(definition, grid)
    if not validation["valid"]:
        raise AnalysisError(validation["errors"])
    if isinstance(definition, dict):
        definition = AutomatonDefinition.model_validate(definition)
    if target is not None:
        errors = validate_initial_state(definition, target)
        if errors:
            raise AnalysisError([{**e, "field": e["field"].replace("initial_state", "target", 1)}
                                 for e in errors])
    return definition


def explore(definition: AutomatonDefinition, grid: Grid, max_steps: int) -> Trajectory:
    """Runs up to max_steps steps and stops at the first repeated state."""
    check_steps(max_steps)
    codec = GridCodec(definition)
    current = [row.copy() for row in grid]
    keys = [codec.encode(current)]
    first_seen = {keys[0]: 0}
    for step in range(1, max_steps + 1):
        current = next_generation(current, definition)
        key = codec.encode(current)
        if key in first_seen:
            start = first_seen[key]
            return Trajectory(keys, first_seen, start, step - start, step, max_steps)
        first_seen[key] = step
        keys.append(key)
    return Trajectory(keys, first_seen, None, None, max_steps, max_steps)


def stable_answer(trajectory: Trajectory) -> tuple[Status, int | None]:
    """Q2: stable means a cycle of length 1."""
    if not trajectory.closed:
        return Status.UNKNOWN, None
    if trajectory.cycle_length == 1:
        return Status.FOUND, trajectory.cycle_start
    return Status.PROVEN_NO, None


def analyze(definition: AutomatonDefinition | dict, grid: Grid, max_steps: int,
            target: Grid | None = None) -> Analysis:
    """The P3 contract function."""
    check_steps(max_steps)
    definition = prepare(definition, grid, target)
    trajectory = explore(definition, grid, max_steps)
    stable_status, stable_generation = stable_answer(trajectory)
    if target is not None:
        subject = "target"
        generation = trajectory.first_seen.get(GridCodec(definition).encode(target))
        if generation is not None:
            status = Status.FOUND
        else:
            status = Status.PROVEN_NO if trajectory.closed else Status.UNKNOWN
    else:
        subject = "cycle"
        status = Status.FOUND if trajectory.closed else Status.UNKNOWN
        generation = trajectory.cycle_start
    return Analysis(
        subject=subject,
        status=status,
        generation=generation,
        cycle_start=trajectory.cycle_start,
        cycle_length=trajectory.cycle_length,
        stable_status=stable_status,
        stable_generation=stable_generation,
        steps_computed=trajectory.steps_computed,
        max_steps=max_steps,
        limit_reached=not trajectory.closed,
    )
