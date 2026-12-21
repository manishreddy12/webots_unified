"""Small 1D CNN architecture matching the checked-in vibration checkpoint."""

import torch
from torch import nn

WINDOW_SIZE = 64
CLASS_NAMES = ("normal", "vibration_anomaly")


class TinyVibrationCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv1d(1, 8, kernel_size=5, padding=2), nn.ReLU(), nn.MaxPool1d(2),
            nn.Conv1d(8, 16, kernel_size=3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool1d(1),
        )
        self.classifier = nn.Linear(16, len(CLASS_NAMES))

    def forward(self, values):
        return self.classifier(self.features(values).squeeze(-1))
