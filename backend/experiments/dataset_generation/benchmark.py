"""Measure validated codecs on identical frames. Run from backend."""
import argparse
import csv
from collections.abc import Iterable, Iterator
import platform
import statistics
import time
from pathlib import Path

import numpy as np

from app.models.automaton import AutomatonDefinition
from app.representation.mapping import state_dtype
from app.representation.format import frame_header, header_bytes
from app.representation import codecs
from .fixtures import benchmark_cases


def _measure(frames: np.ndarray, count: int, repeats: int) -> Iterator[tuple]:
    """Warm codecs, verify round trips, then measure median and IQR per frame."""
    if repeats < 3 or len(frames) == 0:
        raise ValueError("expected frames and at least three repeats")
    implementations = {
        "dense": (lambda x: codecs.encode_dense(x, count), lambda x: codecs.decode_dense(x, count),
                  lambda x: x.nbytes),
        "sparse": (lambda x: codecs.encode_sparse(x, count), codecs.decode_sparse,
                   lambda x: x.indices.nbytes + x.values.nbytes),
        "packed": (lambda x: codecs.encode_packed(x, count), codecs.decode_packed,
                   lambda x: x.data.nbytes),
    }
    encoded = {}
    samples = {}
    for name, (encode, decode, _) in implementations.items():
        encoded[name] = [encode(frame) for frame in frames]
        for frame, value in zip(frames, encoded[name]):
            np.testing.assert_array_equal(decode(value), frame)
        samples[name] = ([], [])
    names = list(implementations)
    for repeat in range(repeats):
        for name in names[repeat % 3:] + names[:repeat % 3]:
            encode, decode, _ = implementations[name]
            for func, inputs, durations in zip((encode, decode), (frames, encoded[name]), samples[name]):
                start = time.perf_counter_ns()
                for item in inputs:
                    func(item)
                durations.append((time.perf_counter_ns() - start) / (1000 * len(inputs)))
    for name, (_, _, size) in implementations.items():
        total = sum(size(x) for x in encoded[name])
        stats = []
        for series in samples[name]:
            q1, q3 = np.percentile(series, [25, 75])
            stats.extend((round(statistics.median(series), 3), round(float(q3 - q1), 3)))
        yield name, total, *stats


def measure(frames: np.ndarray, count: int, repeats: int) -> Iterator[tuple]:
    """Return payload size and formatted median (IQR), as in the original P1 API."""
    for name, size, enc, enc_iqr, dec, dec_iqr in _measure(frames, count, repeats):
        yield name, size, f"{enc:.2f} ({enc_iqr:.2f})", f"{dec:.2f} ({dec_iqr:.2f})"


def benchmark_rows(cases: Iterable[tuple[str, AutomatonDefinition, np.ndarray]],
                   repeats: int) -> Iterator[dict]:
    """Account for numeric payload and one shared UTF-8 header per stack."""
    for case, definition, frames in cases:
        count = len(definition.states)
        entries = np.count_nonzero(frames, axis=(1, 2)).tolist()
        dense_size = frames.size * state_dtype(count).itemsize
        dense_header = frame_header("dense", definition.name, definition.states,
                                    frames.shape[1:], len(frames))
        dense_total = dense_size + len(header_bytes(dense_header))
        for kind, size, enc, enc_iqr, dec, dec_iqr in _measure(frames, count, repeats):
            header = frame_header(kind, definition.name, definition.states, frames.shape[1:],
                                  len(frames), entries if kind == "sparse" else None)
            meta_size = len(header_bytes(header))
            total = size + meta_size
            yield dict(case=case, format=kind, height=definition.height, width=definition.width,
                       frames=len(frames), cells=frames.size, states=count,
                       density=round(sum(entries) / frames.size, 6), payload_B=size,
                       metadata_B=meta_size, total_B=total, B_per_cell=round(total / frames.size, 4),
                       total_vs_dense=round(total / dense_total, 4), encode_us=enc,
                       encode_iqr=enc_iqr, decode_us=dec, decode_iqr=dec_iqr, exact=True)


def write_results(rows: list[dict], repeats: int, output: Path | None = None) -> str:
    """Render the measured rows and optionally write both CSV and Markdown."""
    columns = list(rows[0])
    table = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    table.extend("| " + " | ".join(str(row[k]) for k in columns) + " |" for row in rows)
    report = ("# Benchmark P1\n\n"
              f"{platform.platform()} · {platform.processor()} · Python {platform.python_version()}"
              f" · NumPy {np.__version__} · {repeats} repetări.\n\n"
              "Mediana și IQR în µs/cadru. Dimensiunile sunt în octeți pe scenariu. "
              "Densitatea este fracția celulelor cu ID diferit de 0 pe toate cadrele. "
              "Metodologia și interpretarea sunt în [ghidul P1](README.md).\n\n"
              + "\n".join(table) + "\n")
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        with (output / "benchmark.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        (output / "BENCHMARK.md").write_text(report, encoding="utf-8")
    return report


def main() -> None:
    """Run the standalone benchmark without timing file access or reporting."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("--repeats", type=int, default=15)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rows = list(benchmark_rows(benchmark_cases(args.fixtures), args.repeats))
    report = write_results(rows, args.repeats, args.output)
    if args.output is None:
        print(report)


if __name__ == "__main__":
    main()
