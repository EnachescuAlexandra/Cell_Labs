"""N=20 demonstration adapter, not a general Q2 subsystem. Imported only for verification."""
import numpy as np

from app.engine.runner import ExperimentConfig, run_simulation
from app.ml.preprocessing import stabilization_labels
from app.models.automaton import AutomatonDefinition
from app.representation.mapping import StateMap


def verify_initial_grid(grid: np.ndarray, definition: AutomatonDefinition) -> dict:
    mapping = StateMap(definition.states)
    result = run_simulation(mapping.decode(grid), definition,
                            ExperimentConfig(generations=21, retain_history=True))
    frames = np.stack([mapping.encode(frame) for frame in result['history']])
    label = int(stabilization_labels(frames[None], 20)[0])
    fixed = np.flatnonzero(np.all(frames[:-1] == frames[1:], axis=(1, 2)))
    first = int(fixed[0]) if fixed.size else None
    return dict(label=label, stabilized=bool(label), horizon=20, simulated_through=21,
                first_fixed_generation=first, stable_grid=frames[first].tolist() if first is not None else None,
                message=f'Fixed point reached at generation {first}.' if label else
                        'No fixed point observed within 20 generations. Later stabilization is still possible.')
