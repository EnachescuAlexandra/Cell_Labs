from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike


def state_dtype(count: int) -> np.dtype:
    """Smallest unsigned fixed-width type for IDs 0 through count-1."""
    if type(count) is not int or not 2 <= count <= 2**32:
        raise ValueError("state count must be an integer in [2, 2**32]")
    return np.dtype("u1" if count <= 256 else "<u2" if count <= 65536 else "<u4")


def numeric_grid(grid: ArrayLike, count: int) -> np.ndarray:
    """Validate state IDs before narrowing to their storage dtype."""
    dtype = state_dtype(count)
    if not isinstance(grid, np.ndarray):
        # Mixed Python bool/int rows would otherwise be silently promoted to integers.
        objects = np.asarray(grid, dtype=object)
        if any(isinstance(v, (bool, np.bool_)) for v in objects.flat):
            raise ValueError("boolean cell is not a state ID")
    data = np.asarray(grid)
    if data.ndim != 2 or not data.size or data.dtype.kind not in "ui":
        raise ValueError("expected a non-empty rectangular integer grid")
    if int(data.max()) >= count or int(data.min()) < 0:
        raise ValueError("state ID outside the declared alphabet")
    return np.asarray(data, dtype=dtype, order="C")


@dataclass(frozen=True)
class StateMap:
    states: list[str] | tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.states, (list, tuple)):
            raise ValueError("expected a sequence of state names")
        states = tuple(self.states)
        state_dtype(len(states))
        if any(not isinstance(s, str) or not s or s.strip() != s for s in states):
            raise ValueError("invalid state name")
        if len(set(states)) != len(states):
            raise ValueError("duplicate state")
        object.__setattr__(self, "states", states)

    @property
    def state_to_id(self) -> dict[str, int]:
        """Assign IDs in declaration order."""
        return {state: i for i, state in enumerate(self.states)}

    def encode(self, grid: ArrayLike) -> np.ndarray:
        """Map a symbolic rectangle to an independent numeric array."""
        # Object dtype prevents NumPy from silently converting numbers to strings.
        symbols = np.asarray(grid, dtype=object)
        if symbols.ndim != 2 or not symbols.size:
            raise ValueError("expected a non-empty rectangular symbolic grid")
        lookup = self.state_to_id
        try:
            ids = np.fromiter((lookup[s] for s in symbols.flat),
                              dtype=state_dtype(len(lookup)), count=symbols.size)
        except (KeyError, TypeError) as error:
            raise ValueError("unknown or invalid symbolic state") from error
        return ids.reshape(symbols.shape)

    def decode(self, grid: ArrayLike) -> list[list[str]]:
        """Restore symbols from a validated ID rectangle."""
        ids = numeric_grid(grid, len(self.states))
        return np.asarray(self.states, dtype=object)[ids].tolist()
