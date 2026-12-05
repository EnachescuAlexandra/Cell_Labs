"""Controlled Phase 3 models; all inputs are dense G0 tensors and identity."""
import torch
from torch import nn

from app.ml.model import SmallCNN

ARCHITECTURES = ("original", "compact", "hybrid", "mlp")


class CompactCNN(nn.Module):
    def __init__(self, hybrid=False, normalization=None):
        super().__init__()
        self.hybrid = hybrid
        self.features = nn.Sequential(nn.Conv2d(3, 12, 3, padding=1), nn.ReLU(),
            nn.Conv2d(12, 16, 3, padding=1), nn.ReLU(), nn.AvgPool2d(5))
        self.head = nn.Sequential(nn.Dropout(.2), nn.Linear(261 if hybrid else 258, 32),
                                  nn.ReLU(), nn.Dropout(.2), nn.Linear(32, 1))
        normalization = normalization or {"mean": [0., 0., 0.], "scale": [1., 1., 1.]}
        self.register_buffer("proportion_mean", torch.tensor(normalization["mean"], dtype=torch.float32))
        self.register_buffer("proportion_scale", torch.tensor(normalization["scale"], dtype=torch.float32))

    def forward(self, grids, identities):
        check_shapes(grids, identities)
        pieces = [self.features(grids).flatten(1), identities]
        if self.hybrid:
            pieces.append((grids.mean(dim=(2, 3)) - self.proportion_mean) / self.proportion_scale)
        return self.head(torch.cat(pieces, dim=1)).squeeze(1)


class CompactMLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.head = nn.Sequential(nn.Linear(1202, 32), nn.ReLU(), nn.Dropout(.2),
                                  nn.Linear(32, 16), nn.ReLU(), nn.Dropout(.2), nn.Linear(16, 1))

    def forward(self, grids, identities):
        check_shapes(grids, identities)
        return self.head(torch.cat((grids.flatten(1), identities), dim=1)).squeeze(1)


def check_shapes(grids, identities):
    if grids.ndim != 4 or grids.shape[1:] != (3, 20, 20) or identities.shape != (len(grids), 2):
        raise ValueError("expected grids [B,3,20,20] and identity [B,2]")


def build_model(name: str, normalization=None) -> nn.Module:
    if name == "original":
        return SmallCNN()
    if name in ("compact", "hybrid"):
        return CompactCNN(hybrid=name == "hybrid", normalization=normalization)
    if name == "mlp":
        return CompactMLP()
    raise ValueError(f"unsupported architecture: {name}")
