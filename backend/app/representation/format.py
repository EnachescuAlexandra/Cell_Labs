"""Portable description shared by the P1 numeric codecs and P4."""
import json

import numpy as np

from .mapping import StateMap, state_dtype


def frame_header(kind: str, name: str, states: list[str], shape: tuple[int, int],
                 frame_count: int = 1, nonzero_counts: list[int] | None = None) -> dict:
    """Describe consecutive raw numeric payloads; store shared fields once per history."""
    height, width = shape
    count = len(states)
    if min(height, width, frame_count) < 1:
        raise ValueError("invalid shape or frame count")
    header = dict(version=1, representation=kind, automaton=name, shape=list(shape),
                  cells=height * width, frames=frame_count, state_count=count,
                  state_to_id=StateMap(states).state_to_id, order="C", dtype=state_dtype(count).str)
    if kind == "sparse":
        if (nonzero_counts is None or len(nonzero_counts) != frame_count
                or any(not 0 <= n <= height * width for n in nonzero_counts)):
            raise ValueError("expected one sparse entry count per frame")
        header.update(default_id=0, index_dtype=np.min_scalar_type(height * width - 1).str,
                      entries=nonzero_counts, layout="indices,values per frame")
    elif kind == "packed":
        header.update(bits_per_cell=(count - 1).bit_length(), bit_order="little",
                      padding="high zero bits per frame", buffer_dtype="|u1")
    elif kind != "dense":
        raise ValueError(f"unknown representation {kind}")
    return header


def header_bytes(header: dict) -> bytes:
    """UTF-8 JSON header, deterministic and without whitespace."""
    return json.dumps(header, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
