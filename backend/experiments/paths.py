"""Repository-relative experiment paths and explicit historical provenance mapping."""
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
DATASET_EXPERIMENTS = BACKEND / 'experiments/dataset_generation'
NN_EXPERIMENTS = BACKEND / 'experiments/neural_networks'


def recorded_path(value: str) -> Path:
    """Resolve immutable old manifest paths; never rewrite hashed experiment records.

    This is only for offline tools consuming historical records, not an old-package
    import shim. Current runtime paths point directly to the new locations.
    """
    path = Path(value.replace('\\', '/'))
    if path.parts[:2] == ('p2', 'artifacts'):
        return BACKEND / 'artifacts/ml' / Path(*path.parts[2:])
    if path.parts[:2] == ('p2', 'results') and path.as_posix() == 'p2/results/phase3/REPORT.md':
        return BACKEND.parent / 'docs/experiments/neural_networks/phase3/REPORT.md'
    if path.parts[:1] == ('p1',):
        return DATASET_EXPERIMENTS / Path(*path.parts[1:])
    if path.parts[:1] == ('p2',):
        return NN_EXPERIMENTS / Path(*path.parts[1:])
    return BACKEND / path
