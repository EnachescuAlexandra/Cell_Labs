"""Versioned NPZ + JSON interchange. One directory represents one automaton."""
from collections.abc import Iterator, Sequence
from dataclasses import fields
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from app.models.automaton import AutomatonDefinition
from app.representation.mapping import StateMap, state_dtype
from app.validators.automaton_validator import validate_automaton
from .generation import generate, initial_grid, probability_vector, trajectory_seed
from .subsets import Subset, check_partition, density_schedule, transition_arrays
from .split import DEFAULT_RATIOS, SPLITS, split_trajectories


class Metadata(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: Literal["celllab.p1.v1"]
    axes: Literal["trajectory,time,row,column"]
    order: Literal["C"]
    rng: Literal["PCG64"]
    numpy_version: str
    automaton: AutomatonDefinition
    state_to_id: dict[str, int]
    dtype: str
    master_seed: int = Field(ge=0)
    trajectory_count: int = Field(ge=3)
    steps: int = Field(ge=0)
    probabilities: list[float] | None
    ratios: list[float]
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class ExportMetadata(Metadata):
    """Additional contract for per-split P2 archives."""
    version: Literal["celllab.p1.v2"]
    densities: list[float] | None
    density_by_id: list[float | None]
    seeds_by_id: list[int]
    split_ids: dict[str, list[int]]
    examples: dict[str, int]
    subset_sha256: dict[str, str]
    array_schema: dict[str, str]
    methodology: Literal["independent PCG64 cells; L6 next_generation; whole trajectories"]
    sparse_default_id: Literal[0]
    packed_bits: int
    packed_order: Literal["LSB first; high zero padding per frame"]


SUBSET_FILES = {"train": "train.npz", "validation": "val.npz", "test": "test.npz"}


def _array_schema(dtype: str) -> dict[str, str]:
    return {"X": f"{dtype} [example,row,column]", "y": f"{dtype} [example,row,column]",
            "trajectory_ids": "<i8 [example]", "generation_indices": "<i8 [example]",
            "frames": f"{dtype} [trajectory,time,row,column]", "seeds": "<u8 [trajectory]",
            "split_ids": "<i8 [trajectory in split]"}


@dataclass
class Dataset:
    metadata: Metadata
    frames: np.ndarray
    seeds: np.ndarray
    splits: dict[str, np.ndarray]

    def subset(self, split: str) -> Subset:
        """Return aligned X, y, trajectory IDs and time indices for one group."""
        return transition_arrays(self.frames, self.splits[split])

    def pairs(self, split: str) -> Iterator[tuple[int, int, np.ndarray, np.ndarray]]:
        """Yield (trajectory_id, t, X, y) views for one split, in temporal order."""
        for index in self.splits[split]:
            history = self.frames[index]
            for t in range(len(history) - 1):
                yield int(index), t, history[t], history[t + 1]


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def export_dataset(directory: Path | str, definition: AutomatonDefinition, count: int,
                   steps: int, master_seed: int, *, probabilities: Sequence[float] | None = None,
                   ratios: Sequence[float] = DEFAULT_RATIOS,
                   densities: list[float] | None = None) -> Path:
    """Build and publish a new dataset directory. Existing exports are preserved."""
    directory = Path(directory)
    if directory.exists():
        raise FileExistsError(directory)
    splits = split_trajectories(count, master_seed, ratios)
    schedule = density_schedule(count, densities, splits)
    frames, seeds = generate(definition, count, steps, master_seed, probabilities,
                             densities=schedule if densities is not None else None)
    check_partition(frames, seeds, splits)
    directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory.parent) as tmp:
        staging = Path(tmp) / "dataset"
        staging.mkdir()
        archive = staging / "dataset.npz"
        np.savez(archive, frames=frames, seeds=seeds, **splits)
        hashes = {}
        for name, ids in splits.items():
            arrays = transition_arrays(frames, ids)
            path = staging / SUBSET_FILES[name]
            np.savez(path, **vars(arrays))
            hashes[name] = _digest(path)
        meta = ExportMetadata(version="celllab.p1.v2", axes="trajectory,time,row,column",
                        densities=densities, density_by_id=schedule, seeds_by_id=seeds.tolist(),
                        split_ids={k: v.tolist() for k, v in splits.items()},
                        examples={k: len(v) * steps for k, v in splits.items()},
                        methodology="independent PCG64 cells; L6 next_generation; whole trajectories",
                        array_schema=_array_schema(frames.dtype.str), subset_sha256=hashes,
                        sparse_default_id=0, packed_bits=(len(definition.states)-1).bit_length(),
                        packed_order="LSB first; high zero padding per frame",
                        order="C", rng="PCG64", numpy_version=np.__version__,
                        automaton=definition, state_to_id=StateMap(definition.states).state_to_id,
                        dtype=frames.dtype.str, master_seed=master_seed, trajectory_count=count,
                        steps=steps, probabilities=None if probabilities is None else list(probabilities),
                        ratios=list(ratios), sha256=_digest(archive))
        (staging / "metadata.json").write_text(
            json.dumps(meta.model_dump(by_alias=True), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        staging.rename(directory)
    return directory


def _verify_subsets(directory: Path, ds: Dataset, meta: ExportMetadata) -> None:
    check_partition(ds.frames, ds.seeds, ds.splits)
    schedule = density_schedule(len(ds.frames), meta.densities, ds.splits)
    if (meta.seeds_by_id != ds.seeds.tolist() or meta.density_by_id != schedule
            or meta.split_ids != {k: v.tolist() for k, v in ds.splits.items()}
            or meta.examples != {k: len(v) * meta.steps for k, v in ds.splits.items()}
            or meta.array_schema != _array_schema(ds.frames.dtype.str)
            or set(meta.subset_sha256) != set(SPLITS)
            or meta.packed_bits != (len(meta.automaton.states) - 1).bit_length()):
        raise ValueError("inconsistent dataset manifest")
    if meta.densities is not None and (len(meta.automaton.states) != 2 or meta.probabilities is not None):
        raise ValueError("incompatible binary density settings")
    mapping = StateMap(meta.automaton.states)
    for i, density in enumerate(schedule):
        p = meta.probabilities if density is None else [1 - density, density]
        grid = initial_grid(meta.automaton, int(ds.seeds[i]), p)
        if not np.array_equal(ds.frames[i, 0], mapping.encode(grid)):
            raise ValueError("initial grid inconsistent with seed and distribution")
    for name in SPLITS:
        path = directory / SUBSET_FILES[name]
        if _digest(path) != meta.subset_sha256[name]:
            raise ValueError(f"checksum mismatch for {path.name}")
        expected = ds.subset(name)
        with np.load(path, allow_pickle=False) as data:
            if sorted(data.files) != sorted(vars(expected)):
                raise ValueError(f"invalid keys in {path.name}")
            for field in fields(expected):
                actual = data[field.name]
                ref = getattr(expected, field.name)
                if actual.dtype != ref.dtype or not np.array_equal(actual, ref):
                    raise ValueError(f"misaligned {field.name} in {path.name}")


def load_dataset(directory: Path | str) -> Dataset:
    """Load verified dense histories and trajectory splits for training or benchmarking."""
    directory = Path(directory)
    raw = (directory / "metadata.json").read_bytes()
    header = json.loads(raw)
    model = ExportMetadata if isinstance(header, dict) and header.get("version") == "celllab.p1.v2" else Metadata
    meta = model.model_validate_json(raw)
    definition = meta.automaton
    alphabet = StateMap(definition.states)
    dtype = state_dtype(len(alphabet.states))
    if (validate_automaton(definition) or meta.state_to_id != alphabet.state_to_id
            or meta.dtype != dtype.str):
        raise ValueError("incompatible automaton, mapping or dtype")
    probability_vector(meta.probabilities, len(alphabet.states))
    archive = directory / "dataset.npz"
    if _digest(archive) != meta.sha256:
        raise ValueError("dataset checksum mismatch")
    with np.load(archive, allow_pickle=False) as data:
        if sorted(data.files) != sorted(("frames", "seeds", *SPLITS)):
            raise ValueError("invalid archive keys")
        frames, seeds = data["frames"], data["seeds"]
        splits = {name: data[name] for name in SPLITS}
    n = meta.trajectory_count
    if (frames.shape != (n, meta.steps + 1, definition.height, definition.width)
            or not frames.flags.c_contiguous or frames.dtype != dtype
            or int(frames.max()) >= len(alphabet.states)):
        raise ValueError("invalid frames")
    if (seeds.dtype != np.dtype("<u8") or seeds.shape != (n,)
            or any(int(s) != trajectory_seed(meta.master_seed, i) for i, s in enumerate(seeds))):
        raise ValueError("invalid trajectory seeds")
    expected = split_trajectories(n, meta.master_seed, meta.ratios)
    for name in SPLITS:
        if splits[name].dtype != np.dtype("<i8") or not np.array_equal(splits[name], expected[name]):
            raise ValueError(f"invalid trajectory IDs in {name}")
    dataset = Dataset(meta, frames, seeds, splits)
    if isinstance(meta, ExportMetadata):
        _verify_subsets(directory, dataset, meta)
    return dataset
