"""P4 benchmark entrypoint. From backend: python benchmarks/p4_compare.py --repeats 2."""
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.compression.benchmark import benchmark_all


def main():
    parser = argparse.ArgumentParser(description="Benchmark P4 lossless codecs on shared P1 histories")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--output", type=Path, default=Path("experiments/compression/benchmark_local.csv"))
    args = parser.parse_args()
    rows = benchmark_all(args.output, repeats=args.repeats)
    print(f"{len(rows)} rows written to {args.output}")


if __name__ == "__main__":
    main()
