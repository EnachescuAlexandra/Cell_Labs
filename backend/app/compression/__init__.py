"""CellLab P4 independent lossless compression extension. Existing modules are untouched."""
from .core import (CODECS, CompressionError, DecodedHistory, compress_history,
                   compress_symbolic_history, decompress_history)

__all__ = ["CODECS", "CompressionError", "DecodedHistory", "compress_history",
           "compress_symbolic_history", "decompress_history"]
