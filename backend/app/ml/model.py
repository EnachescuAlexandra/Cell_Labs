"""Two small convolutional blocks and an identity-conditioned classifier."""
import torch
from torch import nn


class SmallCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        )
        self.classifier = nn.Sequential(nn.Linear(802, 64), nn.ReLU(), nn.Linear(64, 1))

    def forward(self, grids, identities):
        if grids.ndim != 4 or grids.shape[1:] != (3, 20, 20) or identities.shape != (len(grids), 2):
            raise ValueError("expected grids [B,3,20,20] and identity [B,2]")
        features = self.features(grids).flatten(1)
        return self.classifier(torch.cat((features, identities), dim=1)).squeeze(1)
