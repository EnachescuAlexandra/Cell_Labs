"""Numeric G0 -> one-hot tensors; safe to import during direct inference."""
import numpy as np
import torch
from torch.nn import functional as F

from app.ml.contract import AUTOMATA, STATES


def encode_initials(grids: np.ndarray, identities: np.ndarray) -> tuple[torch.Tensor, torch.Tensor]:
    if (not isinstance(grids, np.ndarray) or grids.ndim != 3 or grids.shape[1:] != (20, 20)
            or not len(grids) or grids.dtype.kind not in "ui"
            or not isinstance(identities, np.ndarray) or identities.shape != (len(grids),)
            or identities.dtype.kind not in "ui" or np.any(identities < 0)
            or np.any(identities >= len(AUTOMATA)) or np.any(grids < 0)):
        raise ValueError("expected integer G0 [B,20,20] and supported identities [B]")
    for index, name in enumerate(AUTOMATA):
        if np.any(grids[identities == index] >= len(STATES[name])):
            raise ValueError(f"state ID outside {name} mapping")
    x = F.one_hot(torch.from_numpy(grids.astype(np.int64)), num_classes=3).permute(0, 3, 1, 2).float()
    identity = F.one_hot(torch.from_numpy(identities.astype(np.int64)), num_classes=2).float()
    return x, identity
