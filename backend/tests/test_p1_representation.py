from dataclasses import replace

import numpy as np
import pytest

from app.representation.codecs import (
    decode_dense, decode_packed, decode_sparse, encode_dense, encode_packed, encode_sparse,
)
from app.representation.mapping import StateMap


def test_mapping_preserves_order_orientation_and_input():
    mapping = StateMap(["1", "0", "FIRE"])
    symbols = [["0", "1", "FIRE"], ["FIRE", "0", "1"]]
    ids = mapping.encode(symbols)
    assert mapping.state_to_id == {"1": 0, "0": 1, "FIRE": 2}
    assert ids.tolist() == [[1, 0, 2], [2, 1, 0]]
    assert mapping.decode(ids) == symbols
    ids[0, 0] = 2
    assert symbols[0][0] == "0"


@pytest.mark.parametrize("states", [["a", "a"], [""], ["a", " b"], ["a", 1]])
def test_invalid_alphabet(states):
    with pytest.raises(ValueError):
        StateMap(states)


@pytest.mark.parametrize("bad", [[], [[]], ["x"], [["x"], ["x", "z"]], [["unknown"]], [[1]]])
def test_invalid_symbols(bad):
    with pytest.raises(ValueError):
        StateMap(["x", "1"]).encode(bad)


@pytest.mark.parametrize("count", [2, 3, 4, 17, 256, 257, 65537])
@pytest.mark.parametrize("shape", [(1, 1), (2, 9), (7, 3)])
def test_all_codecs(count, shape):
    source = np.random.default_rng(42).integers(count, size=shape, dtype=np.int64)
    source[0, 0] = count - 1
    grid = source.T  # also exercise strided, non-C-contiguous inputs
    original = grid.copy()
    dense = encode_dense(grid, count)
    sparse = encode_sparse(grid, count)
    packed = encode_packed(grid, count)
    assert packed.data.size == (grid.size * (count - 1).bit_length() + 7) // 8
    for result in (decode_dense(dense, count), decode_sparse(sparse), decode_packed(packed)):
        np.testing.assert_array_equal(result, original)
        assert result.flags.c_contiguous
        assert result.dtype == dense.dtype
        assert not np.shares_memory(result, grid)
    np.testing.assert_array_equal(grid, original)


@pytest.mark.parametrize("grid", [[[-1]], [[3]], [[1.0]], [[True]], [], [[[1]]]])
def test_invalid_ids(grid):
    for encoder in (encode_dense, encode_sparse, encode_packed):
        with pytest.raises(ValueError):
            encoder(grid, 3)


def test_packed_wire_format_and_invalid_payloads():
    data = encode_packed([[0, 1, 2]], 3)
    assert data.data.tolist() == [36]
    for payload in ([255], [3], [], [36, 0]):
        with pytest.raises(ValueError):
            decode_packed(replace(data, data=np.asarray(payload, dtype=np.uint8)))


def test_sparse_zero_and_invalid_entries():
    sparse = encode_sparse([[0, 0]], 2)
    assert not sparse.indices.size and not sparse.values.size
    assert decode_sparse(sparse).tolist() == [[0, 0]]
    for indices, values in (([0, 0], [1, 1]), ([2], [1]), ([0], [0]), ([0], [2]), ([0], [])):
        with pytest.raises(ValueError):
            decode_sparse(replace(sparse, indices=np.array(indices, dtype=np.uint8),
                                  values=np.array(values, dtype=np.uint8)))
