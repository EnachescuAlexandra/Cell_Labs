"""Row-major numeric grid codecs. The alphabet size is part of the contract."""
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike

from .mapping import numeric_grid, state_dtype


def encode_dense(grid: ArrayLike, count: int) -> np.ndarray:
    """Copy validated IDs into compact row-major storage."""
    return numeric_grid(grid, count).copy(order="C")


def decode_dense(encoded: np.ndarray, count: int) -> np.ndarray:
    """Return an independent dense grid."""
    return encode_dense(encoded, count)


@dataclass(frozen=True)
class SparseGrid:
    shape: tuple[int, int]
    count: int
    indices: np.ndarray
    values: np.ndarray


@dataclass(frozen=True)
class PackedGrid:
    shape: tuple[int, int]
    count: int
    data: np.ndarray


def _size(shape):
    if len(shape) != 2 or any(type(n) is not int or n < 1 for n in shape):
        raise ValueError("invalid grid shape")
    return shape[0] * shape[1]


def encode_sparse(grid: ArrayLike, count: int) -> SparseGrid:
    """Store increasing flat positions and values for cells with nonzero IDs."""
    data = numeric_grid(grid, count)
    flat = data.ravel()
    positions = np.flatnonzero(flat)
    dtype = np.min_scalar_type(flat.size - 1)
    return SparseGrid(data.shape, count, positions.astype(dtype), flat[positions])


def decode_sparse(encoded: SparseGrid) -> np.ndarray:
    """Validate sparse entries and restore the implicit zero-ID background."""
    size = _size(encoded.shape)
    dtype = state_dtype(encoded.count)
    indices, values = encoded.indices, encoded.values
    if (indices.ndim != 1 or indices.dtype.kind != "u" or values.shape != indices.shape
            or values.dtype != dtype):
        raise ValueError("invalid sparse arrays")
    if indices.size and (int(indices[-1]) >= size or np.any(indices[1:] <= indices[:-1])
                         or int(values.min()) == 0 or int(values.max()) >= encoded.count):
        raise ValueError("invalid sparse entries")
    result = np.zeros(size, dtype=dtype)
    result[indices] = values
    return result.reshape(encoded.shape)


def encode_packed(grid: ArrayLike, count: int) -> PackedGrid:
    """Pack minimum-width IDs into bytes, least-significant bit first."""
    data = numeric_grid(grid, count)
    width = (count - 1).bit_length()
    if width == 1:
        payload = np.packbits(data, bitorder="little")
    else:
        shifts = np.arange(width, dtype=data.dtype)
        bits = ((data.ravel()[:, None] >> shifts) & 1).astype(np.uint8)
        payload = np.packbits(bits, bitorder="little")
    return PackedGrid(data.shape, count, payload)


def decode_packed(encoded: PackedGrid) -> np.ndarray:
    """Unpack IDs, rejecting invalid lengths, codes and nonzero padding."""
    dtype = state_dtype(encoded.count)
    size = _size(encoded.shape)
    width = (encoded.count - 1).bit_length()
    length = size * width
    data = encoded.data
    if data.dtype != np.uint8 or data.shape != ((length + 7) // 8,):
        raise ValueError("invalid packed payload")
    if length % 8 and int(data[-1]) >> (length % 8):
        raise ValueError("nonzero padding")
    bits = np.unpackbits(data, count=length, bitorder="little")
    if width == 1:
        return bits.reshape(encoded.shape)
    words = bits.reshape(size, width).astype(dtype)
    ids = np.bitwise_or.reduce(words << np.arange(width, dtype=dtype), axis=1)
    return numeric_grid(ids.reshape(encoded.shape), encoded.count)
