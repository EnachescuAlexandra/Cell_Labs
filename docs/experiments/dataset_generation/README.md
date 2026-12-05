# Dataset and representation experiments — original P1 contribution

The original `backend/p1/` contents now live under
`backend/experiments/dataset_generation/`. Reusable P1 algorithms remain unchanged
in `backend/app/datasets/` and `backend/app/representation/`.

- [Usage, contracts and reproduction](../../../backend/experiments/dataset_generation/README.md).
- [Measured benchmark](../../../backend/experiments/dataset_generation/BENCHMARK.md) and
  [CSV](../../../backend/experiments/dataset_generation/benchmark.csv).
- [Original traceability report](../../../backend/experiments/dataset_generation/RAPORT_P1.md).
- [Delivered demonstration metadata](../../../backend/experiments/dataset_generation/demo/metadata.json).
- [Shared fixture definitions](../../../backend/experiments/dataset_generation/fixtures.py).

The original P1 reports remain beside their linked CSV, demo and fixture evidence
to preserve bytes and relative links. Historical command paths use the
[relocation mapping](../../architecture/RELOCATION.md). The active usage guide
contains the new commands. All small delivered archives were moved unchanged;
no generation, codec, benchmark methodology or scientific result was changed.
