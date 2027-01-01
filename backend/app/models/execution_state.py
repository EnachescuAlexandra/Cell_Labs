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
        if self.rng_state is not None:
            if len(self.rng_state) != 3:
                raise ValueError("RNG state requires version, integer state and Gaussian cache")
            version, internal, gaussian = self.rng_state
            if type(version) is not int or version != 3 or not isinstance(internal, list) or len(internal) != 625:
                raise ValueError("Invalid MT19937 RNG state")
            if any(type(value) is not int or not 0 <= value <= 2**32 - 1 for value in internal[:-1]):
                raise ValueError("Invalid MT19937 state word")
            if type(internal[-1]) is not int or not 0 <= internal[-1] <= 624:
                raise ValueError("Invalid MT19937 schedule index")
            if gaussian is not None and type(gaussian) not in (int, float):
                raise ValueError("Invalid RNG Gaussian cache")
        pending = [self.rng_state]
        while pending:
            value = pending.pop()
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("Agent variables and RNG state must be finite JSON")
            if isinstance(value, list):
                pending.extend(value)
            if isinstance(value, dict):
                pending.extend(value.values())
        return self
