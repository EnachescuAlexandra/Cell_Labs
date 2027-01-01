"""Proposed execution state interface for C. Serialization remains owned by C."""
import math
from pydantic import Field, JsonValue, model_validator
from app.models.ir import Agent, StrictModel

Cell = str | int | float


class ExecutionState(StrictModel):
    grid: list[list[Cell]]
    agents: list[Agent] = Field(default_factory=list, max_length=10000)
    numeric_fields: dict[str, list[list[int | float]]] = Field(default_factory=dict)
    rng_state: list[JsonValue] | None = None
    schedule_position: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def finite_rectangular(self):
        if not self.grid or not self.grid[0] or len(self.grid) > 100 or len(self.grid[0]) > 100:
            raise ValueError("Grid dimensions must be in [1,100]")
        height, width = len(self.grid), len(self.grid[0])
        for grid in [self.grid, *self.numeric_fields.values()]:
            if len(grid) != height or any(len(row) != width for row in grid):
                raise ValueError("All fields must have matching rectangular dimensions")
            if any(type(value) is bool or (isinstance(value, (int, float)) and not math.isfinite(value)) for row in grid for value in row):
                raise ValueError("State values must be finite and cannot be booleans")
        if len({a.id for a in self.agents}) != len(self.agents) or len({(a.row, a.col) for a in self.agents}) != len(self.agents):
            raise ValueError("Agent identities and positions must be unique")
        if any(a.row >= height or a.col >= width for a in self.agents):
            raise ValueError("Agent outside grid")
        pending = [self.rng_state, *[agent.vars for agent in self.agents]]
        while pending:
            value = pending.pop()
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("Agent variables and RNG state must be finite JSON")
            if isinstance(value, list):
                pending.extend(value)
            if isinstance(value, dict):
                pending.extend(value.values())
        return self
