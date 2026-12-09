"""P4: Lossless, versioned cellular-history compression; depends only on P1's state contract.

No existing simulator, dataset, representation, storage, API, or frontend files are modified.
CLP4 archives contain a little-endian numeric history plus self-describing JSON metadata.
"""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass
import hashlib
import heapq
import json
import struct
import zlib
from typing import Sequence

import numpy as np

from app.representation.mapping import StateMap, numeric_grid, state_dtype

MAGIC = b"CLP4"
VERSION = 2  # v2 binds the metadata and the decoded numeric history into one checksum.
MAX_TOTAL_CELLS = 2_000_000  # Protect standalone import tool from huge untrusted files.
MAX_HEADER_BYTES = 100_000
CODECS = ("raw", "rle", "huffman", "lz77", "delta", "delta_ref", "deflate")


class CompressionError(ValueError):
    """Invalid arguments, incompatible packet, or corrupted compressed data."""


@dataclass(frozen=True)
class DecodedHistory:
    frames: np.ndarray  # (time,row,column), independent P1 numeric uint8/16/32
    states: tuple[str, ...]
    automaton: str
    codec: str
    keyframe_interval: int

    def symbolic_frames(self) -> list[list[list[str]]]:
        mapping = StateMap(self.states)
        return [mapping.decode(frame) for frame in self.frames]


def _varint_encode(number: int, output: bytearray) -> None:
    if type(number) is not int or number < 0:
        raise CompressionError("varint must be a nonnegative integer")
    while number >= 128:
        output.append((number & 127) | 128)
        number >>= 7
    output.append(number)


def _varint_decode(payload: bytes, pos: int) -> tuple[int, int]:
    value = 0
    for shift in range(0, 70, 7):
        if pos >= len(payload):
            raise CompressionError("truncated varint")
        byte = payload[pos]
        pos += 1
        value |= (byte & 127) << shift
        if not (byte & 128):
            return value, pos
    raise CompressionError("varint is too long")


def _check_frames(frames: np.ndarray | Sequence, states: Sequence[str]) -> np.ndarray:
    mapping = StateMap(states)
    arr = np.asarray(frames)
    if arr.ndim == 2:
        arr = arr[np.newaxis, ...]
    if arr.ndim != 3 or not all(n > 0 for n in arr.shape):
        raise CompressionError("expected a nonempty (frames, rows, columns) numeric array")
    if int(np.prod(arr.shape)) > MAX_TOTAL_CELLS:
        raise CompressionError("too many cells for the portable P4 archive")
    try:
        result = np.stack([numeric_grid(frame, len(mapping.states)) for frame in arr])
    except (ValueError, TypeError) as exc:
        raise CompressionError(f"invalid numeric history: {exc}") from exc
    return np.ascontiguousarray(result)


def _rle_encode(values: Sequence[int]) -> bytes:
    out = bytearray()
    if len(values) == 0:
        return b""
    previous, size = int(values[0]), 1
    for v in values[1:]:
        v = int(v)
        if v == previous:
            size += 1
        else:
            _varint_encode(size, out)
            _varint_encode(previous, out)
            previous, size = v, 1
    _varint_encode(size, out)
    _varint_encode(previous, out)
    return bytes(out)


def _rle_decode(data: bytes, count: int, state_count: int) -> list[int]:
    values = []
    pos = 0
    while pos < len(data):
        size, pos = _varint_decode(data, pos)
        value, pos = _varint_decode(data, pos)
        if size == 0 or value >= state_count or len(values) + size > count:
            raise CompressionError("invalid RLE run")
        values.extend([value] * size)
    if len(values) != count:
        raise CompressionError("RLE decoded an incorrect number of values")
    return values


def _huffman_lengths(values: Sequence[int]) -> dict[int, int]:
    freqs = Counter(int(v) for v in values)
    if len(freqs) == 1:
        return {next(iter(freqs)): 1}
    heap = []
    for symbol, weight in freqs.items():
        heapq.heappush(heap, (weight, symbol, symbol))
    while len(heap) > 1:
        f1, m1, a = heapq.heappop(heap)
        f2, m2, b = heapq.heappop(heap)
        heapq.heappush(heap, (f1 + f2, min(m1, m2), (a, b)))
    depths = {}

    def visit(node: object, depth: int) -> None:
        if isinstance(node, int):
            depths[node] = depth
        else:
            left, right = node
            visit(left, depth + 1)
            visit(right, depth + 1)

    visit(heap[0][2], 0)
    return depths


def _canonical_codes(lengths: dict[int, int]) -> dict[int, tuple[int, int]]:
    if not lengths or any(type(symbol) is not int or symbol < 0 or type(length) is not int
                          or length < 1 or length > 128 for symbol, length in lengths.items()):
        raise CompressionError("invalid Huffman code lengths")
    ordered = sorted(lengths.items(), key=lambda item: (item[1], item[0]))
    code = 0
    last_length = 0
    result = {}
    for symbol, length in ordered:
        code <<= length - last_length
        if code >= (1 << length):
            raise CompressionError("oversubscribed Huffman tree")
        result[symbol] = (code, length)
        code += 1
        last_length = length
    return result


def _huffman_encode(values: Sequence[int]) -> tuple[bytes, dict]:
    lengths = _huffman_lengths(values)
    codes = _canonical_codes(lengths)
    out = bytearray()
    current, used, bits = 0, 0, 0
    for v in values:
        code, width = codes[int(v)]
        for bit_pos in range(width - 1, -1, -1):
            current = (current << 1) | ((code >> bit_pos) & 1)
            used += 1
            bits += 1
            if used == 8:
                out.append(current)
                current, used = 0, 0
    if used:
        out.append(current << (8 - used))
    return bytes(out), {"code_lengths": [[k, lengths[k]] for k in sorted(lengths)], "bit_count": bits}


def _huffman_decode(data: bytes, detail: dict, count: int, state_count: int) -> list[int]:
    raw_lengths = detail.get("code_lengths")
    bit_count = detail.get("bit_count")
    if (not isinstance(raw_lengths, list) or not isinstance(bit_count, int)
            or isinstance(bit_count, bool) or bit_count < 1 or (bit_count + 7) // 8 != len(data)):
        raise CompressionError("invalid Huffman metadata or payload length")
    lengths = {}
    for pair in raw_lengths:
        if (not isinstance(pair, list) or len(pair) != 2 or type(pair[0]) is not int
                or type(pair[1]) is not int or pair[0] in lengths or not 0 <= pair[0] < state_count):
            raise CompressionError("invalid Huffman symbol table")
        lengths[pair[0]] = pair[1]
    codebook = _canonical_codes(lengths)
    reverse = {(code, width): symbol for symbol, (code, width) in codebook.items()}
    if bit_count % 8 and data[-1] & ((1 << (8 - (bit_count % 8))) - 1):
        raise CompressionError("nonzero Huffman padding")
    output = []
    code, length = 0, 0
    for pos in range(bit_count):
        code = (code << 1) | ((data[pos // 8] >> (7 - pos % 8)) & 1)
        length += 1
        symbol = reverse.get((code, length))
        if symbol is not None:
            output.append(symbol)
            if len(output) > count:
                raise CompressionError("too many Huffman decoded symbols")
            code, length = 0, 0
        if length > 128:
            raise CompressionError("invalid Huffman bitstream")
    if length or len(output) != count:
        raise CompressionError("incomplete Huffman bitstream")
    return output


def _lz77_encode(values: Sequence[int], *, window: int = 4096, max_match: int = 255) -> bytes:
    out = bytearray()
    positions: dict[tuple[int, int, int], deque[int]] = defaultdict(deque)
    n = len(values)
    i = 0
    while i < n:
        best_length, best_distance = 0, 0
        key = tuple(int(v) for v in values[i:i+3])
        if len(key) == 3:
            queue = positions[key]
            while queue and i - queue[0] > window:
                queue.popleft()
            for previous in list(queue)[-16:][::-1]:
                width = 3
                while width < min(max_match, n - i) and int(values[previous + width]) == int(values[i + width]):
                    width += 1
                if width > best_length:
                    best_length, best_distance = width, i - previous
                    if width == max_match:
                        break
        if best_length >= 4:
            out.append(1)
            _varint_encode(best_distance, out)
            _varint_encode(best_length, out)
            span = best_length
        else:
            out.append(0)
            _varint_encode(int(values[i]), out)
            span = 1
        for consumed in range(i, min(i + span, n)):
            if consumed + 2 < n:
                seq = tuple(int(v) for v in values[consumed:consumed+3])
                queue = positions[seq]
                queue.append(consumed)
                if len(queue) > 64:
                    queue.popleft()
        i += span
    return bytes(out)


def _lz77_decode(data: bytes, count: int, state_count: int) -> list[int]:
    out = []
    pos = 0
    while pos < len(data):
        tag = data[pos]
        pos += 1
        if tag == 0:
            value, pos = _varint_decode(data, pos)
            if value >= state_count:
                raise CompressionError("invalid LZ77 literal")
            out.append(value)
        elif tag == 1:
            distance, pos = _varint_decode(data, pos)
            length, pos = _varint_decode(data, pos)
            if not 1 <= distance <= min(4096, len(out)) or not 4 <= length <= 255:
                raise CompressionError("invalid LZ77 reference")
            if len(out) + length > count:
                raise CompressionError("LZ77 decoded too many symbols")
            for _ in range(length):
                out.append(out[-distance])
        else:
            raise CompressionError("unknown LZ77 token")
        if len(out) > count:
            raise CompressionError("LZ77 decoded too many values")
    if len(out) != count:
        raise CompressionError("LZ77 decoded an incorrect number of values")
    return out


def _delta_encode(frames: np.ndarray, *, interval: int, references: bool) -> bytes:
    out = bytearray()
    keys: dict[bytes, int] = {}
    for t, frame in enumerate(frames):
        raw = frame.tobytes(order="C")
        digest = hashlib.sha256(raw).digest()
        if references and t and digest in keys and np.array_equal(frames[keys[digest]], frame):
            out.append(2)  # exact previous occurrence; steps back
            _varint_encode(t - keys[digest], out)
        elif t == 0 or t % interval == 0:
            out.append(0)  # complete keyframe
            out.extend(raw)
        else:
            old = frames[t - 1].ravel()
            new = frame.ravel()
            indices = np.flatnonzero(new != old)
            delta = bytearray()
            _varint_encode(int(len(indices)), delta)
            previous = -1
            for position in indices:
                position = int(position)
                _varint_encode(position - previous, delta)
                _varint_encode(int(new[position]), delta)
                previous = position
            if len(delta) < len(raw):
                out.append(1)
                out.extend(delta)
            else:
                out.append(0)
                out.extend(raw)
        keys[digest] = t
    return bytes(out)


def _delta_decode(data: bytes, frames: int, height: int, width: int, dtype: np.dtype,
                  state_count: int, *, interval: int, references: bool) -> np.ndarray:
    result = []
    pos, frame_bytes, cells = 0, height * width * dtype.itemsize, height * width
    for t in range(frames):
        if pos >= len(data):
            raise CompressionError("truncated delta stream")
        tag = data[pos]
        pos += 1
        if tag == 0:
            if len(data) - pos < frame_bytes:
                raise CompressionError("truncated delta keyframe")
            frame = np.frombuffer(data[pos:pos+frame_bytes], dtype=dtype).copy().reshape(height, width)
            pos += frame_bytes
            if int(frame.max()) >= state_count:
                raise CompressionError("invalid keyframe state ID")
        elif tag == 1 and t:
            changes, pos = _varint_decode(data, pos)
            if changes > cells:
                raise CompressionError("too many delta changes")
            frame = result[-1].copy().reshape(-1)
            previous = -1
            for _ in range(changes):
                step, pos = _varint_decode(data, pos)
                value, pos = _varint_decode(data, pos)
                position = previous + step
                if step == 0 or position >= cells or value >= state_count:
                    raise CompressionError("invalid delta change")
                frame[position] = value
                previous = position
            frame = frame.reshape(height, width)
        elif tag == 2 and t and references:
            steps_back, pos = _varint_decode(data, pos)
            if not 1 <= steps_back <= t:
                raise CompressionError("invalid historical frame reference")
            frame = result[t - steps_back].copy()
        else:
            raise CompressionError("invalid delta frame tag")
        result.append(frame)
    if pos != len(data):
        raise CompressionError("trailing bytes in delta stream")
    return np.stack(result)


def _deflate_decode(data: bytes, maximum: int) -> bytes:
    try:
        stream = zlib.decompressobj()
        decoded = stream.decompress(data, maximum + 1)
        if len(decoded) > maximum or not stream.eof or stream.unused_data or stream.unconsumed_tail:
            raise CompressionError("invalid or oversized DEFLATE stream")
        return decoded
    except zlib.error as exc:
        raise CompressionError(f"corrupted DEFLATE stream: {exc}") from exc


def _integrity_digest(raw: bytes, header: dict) -> str:
    """Hash the *decoded* history and all semantic metadata, excluding only the digest itself.

    Canonical JSON makes the digest independent of JSON object key order, while
    preserving meaningful ordering inside arrays such as ``states`` and ``shape``.
    Length prefixes and a format-specific domain prevent ambiguous concatenation.
    """
    unsigned = {key: value for key, value in header.items() if key != "sha256"}
    metadata = json.dumps(unsigned, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")
    checksum = hashlib.sha256()
    checksum.update(b"CLP4\x00metadata+history\x00v2")
    checksum.update(struct.pack(">I", len(metadata)))
    checksum.update(metadata)
    checksum.update(struct.pack(">Q", len(raw)))
    checksum.update(raw)
    return checksum.hexdigest()


def compress_history(frames: np.ndarray | Sequence, states: Sequence[str], *, codec: str = "rle",
                     automaton: str = "Custom automaton", keyframe_interval: int = 20) -> bytes:
    """Compress numeric frames with no information loss. Reuses P1 state->ID order."""
    if codec not in CODECS:
        raise CompressionError(f"unknown codec: {codec}")
    if type(keyframe_interval) is not int or not 1 <= keyframe_interval <= 10_000:
        raise CompressionError("keyframe_interval must be an integer in [1,10000]")
    if not isinstance(automaton, str) or not 1 <= len(automaton) <= 200:
        raise CompressionError("invalid automaton name")
    grid = _check_frames(frames, states)
    flat = grid.ravel(order="C")
    header = {"format": "celllab.p4.history", "version": VERSION, "codec": codec,
              "automaton": automaton, "states": list(StateMap(states).states),
              "shape": [int(grid.shape[1]), int(grid.shape[2])], "frames": int(grid.shape[0]),
              "order": "C", "dtype": grid.dtype.str, "keyframe_interval": keyframe_interval}
    if codec == "raw":
        payload = grid.tobytes(order="C")
    elif codec == "rle":
        payload = _rle_encode(flat)
    elif codec == "huffman":
        payload, info = _huffman_encode(flat)
        header.update(info)
    elif codec == "lz77":
        payload = _lz77_encode(flat)
    elif codec == "deflate":
        payload = zlib.compress(grid.tobytes(order="C"), level=9)
    elif codec in ("delta", "delta_ref"):
        payload = _delta_encode(grid, interval=keyframe_interval, references=codec == "delta_ref")
    header["sha256"] = _integrity_digest(grid.tobytes(order="C"), header)
    encoded_header = json.dumps(header, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(encoded_header) > MAX_HEADER_BYTES:
        raise CompressionError("metadata is too large")
    return struct.pack(">4sBI", MAGIC, VERSION, len(encoded_header)) + encoded_header + payload


def decompress_history(archive: bytes) -> DecodedHistory:
    """Read a CLP4 v2 archive; verify numeric data and semantic metadata together."""
    if not isinstance(archive, bytes) or len(archive) < 9:
        raise CompressionError("expected a CLP4 byte archive")
    magic, version, header_size = struct.unpack(">4sBI", archive[:9])
    if magic != MAGIC or version != VERSION or not 0 < header_size <= MAX_HEADER_BYTES:
        raise CompressionError("unknown CLP4 format or version; v1 archives used a data-only checksum and must be re-exported")
    if len(archive) < 9 + header_size:
        raise CompressionError("truncated archive header")
    try:
        header = json.loads(archive[9:9+header_size].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CompressionError("invalid archive JSON header") from exc
    if not isinstance(header, dict) or header.get("format") != "celllab.p4.history" or header.get("version") != VERSION:
        raise CompressionError("incompatible archive schema")
    codec = header.get("codec")
    if codec not in CODECS or header.get("order") != "C":
        raise CompressionError("unsupported codec or order")
    states = header.get("states")
    try:
        state_map = StateMap(states)
        K = len(state_map.states)
    except (ValueError, TypeError) as exc:
        raise CompressionError("invalid state mapping") from exc
    shape = header.get("shape")
    frame_count = header.get("frames")
    interval = header.get("keyframe_interval")
    if (not isinstance(shape, list) or len(shape) != 2 or any(type(v) is not int or v < 1 for v in shape)
            or type(frame_count) is not int or frame_count < 1
            or type(interval) is not int or not 1 <= interval <= 10_000
            or frame_count * shape[0] * shape[1] > MAX_TOTAL_CELLS):
        raise CompressionError("invalid archive shape or frame count")
    dtype = state_dtype(K)
    if header.get("dtype") != dtype.str:
        raise CompressionError("inconsistent numeric state type")
    digest = header.get("sha256")
    if not isinstance(digest, str) or len(digest) != 64:
        raise CompressionError("missing SHA-256 integrity value")
    total = frame_count * shape[0] * shape[1]
    expected_bytes = total * dtype.itemsize
    payload = archive[9+header_size:]
    if codec == "raw":
        raw = payload
    elif codec == "deflate":
        raw = _deflate_decode(payload, expected_bytes)
    elif codec == "rle":
        raw = np.asarray(_rle_decode(payload, total, K), dtype=dtype).tobytes()
    elif codec == "huffman":
        raw = np.asarray(_huffman_decode(payload, header, total, K), dtype=dtype).tobytes()
    elif codec == "lz77":
        raw = np.asarray(_lz77_decode(payload, total, K), dtype=dtype).tobytes()
    elif codec in ("delta", "delta_ref"):
        values = _delta_decode(payload, frame_count, shape[0], shape[1], dtype, K,
                               interval=interval, references=codec == "delta_ref")
        raw = values.tobytes(order="C")
    if len(raw) != expected_bytes or _integrity_digest(raw, header) != digest:
        raise CompressionError("decoded history or archive metadata failed SHA-256 integrity check")
    values = np.frombuffer(raw, dtype=dtype).copy().reshape(frame_count, *shape)
    if int(values.max()) >= K:
        raise CompressionError("invalid state IDs in decoded history")
    name = header.get("automaton")
    if not isinstance(name, str) or not name:
        raise CompressionError("invalid automaton name")
    return DecodedHistory(values, state_map.states, name, codec, interval)


def compress_symbolic_history(frames: Sequence[Sequence[Sequence[str]]], states: Sequence[str],
                              **kwargs) -> bytes:
    """Convenient adapter for preexisting JSON grids; never mutates the source."""
    mapping = StateMap(states)
    return compress_history(np.stack([mapping.encode(frame) for frame in frames]), states, **kwargs)
