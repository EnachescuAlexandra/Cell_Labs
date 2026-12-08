"""P4 command line: python -m app.compression {examples,benchmark,pack,inspect}."""
from __future__ import annotations
import argparse
from pathlib import Path

from .benchmark import benchmark_all, benchmark_history, p1_footprints
from .core import CODECS, compress_history, decompress_history
from .examples import examples, named_example


def main() -> None:
    parser = argparse.ArgumentParser(description="CellLab P4 compression extension (no existing files changed)")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("examples", help="list the shared P1 benchmark scenarios")
    bench = sub.add_parser("benchmark", help="export codec measurements for every P1 scenario")
    bench.add_argument("--output", type=Path, default=Path("experiments/compression/benchmark.csv"))
    bench.add_argument("--repeats", type=int, default=2)
    pack = sub.add_parser("pack", help="compress one existing P1 example")
    pack.add_argument("--case", choices=sorted(examples()), default="blinker")
    pack.add_argument("--codec", choices=CODECS, default="delta_ref")
    pack.add_argument("--output", type=Path, required=True)
    pack.add_argument("--keyframe-interval", type=int, default=20)
    read = sub.add_parser("inspect", help="decode, validate, and describe .clp4 file")
    read.add_argument("archive", type=Path)
    args = parser.parse_args()
    if args.action == "examples":
        for name, (_, frames) in examples().items():
            print(f"{name}: {frames.shape[0]} frames, {frames.shape[1]}×{frames.shape[2]} cells")
    elif args.action == "benchmark":
        rows = benchmark_all(args.output, repeats=args.repeats)
        print(f"Exported {len(rows)} benchmark results to {args.output}")
    elif args.action == "pack":
        definition, frames = named_example(args.case)
        archive = compress_history(frames, definition.states, codec=args.codec,
                                   automaton=definition.name, keyframe_interval=args.keyframe_interval)
        args.output.parent.mkdir(exist_ok=True, parents=True)
        args.output.write_bytes(archive)
        result = decompress_history(archive)
        print(f"Saved {len(archive)} bytes to {args.output}; verified {len(result.frames)} frames")
    elif args.action == "inspect":
        history = decompress_history(args.archive.read_bytes())
        print(f"Verified CLP4: {history.automaton}; codec={history.codec}; "
              f"shape={history.frames.shape}; states={history.states}")


if __name__ == "__main__":
    main()
