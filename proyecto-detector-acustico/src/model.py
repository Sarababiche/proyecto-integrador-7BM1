"""
CNN pequeña para clasificar espectrogramas log-mel (40 x 98) en 4 clases.

Diseño pensado para el borde:
- 4 bloques conv 3x3 + BatchNorm + ReLU (la BN se fusiona con la conv al exportar)
- Max pooling para reducir el tamaño rápidamente
- Global average pooling en vez de capas densas grandes -> pocos parámetros
Parámetros: 39 796 (≈ 160 KB en FP32, ≈ 40 KB en INT8). Cabe en un ESP32-S3.
"""
import torch
import torch.nn as nn


def block(cin, cout):
    return nn.Sequential(nn.Conv2d(cin, cout, 3, padding=1, bias=False),
                         nn.BatchNorm2d(cout), nn.ReLU(inplace=True))


class TinyAudioCNN(nn.Module):
    def __init__(self, n_classes=4):
        super().__init__()
        self.features = nn.Sequential(
            block(1, 16), nn.MaxPool2d(2),     # 40x98 -> 20x49
            block(16, 32), nn.MaxPool2d(2),    # -> 10x24
            block(32, 48), nn.MaxPool2d(2),    # -> 5x12
            block(48, 48),
            nn.AdaptiveAvgPool2d(1),
        )
        self.dropout = nn.Dropout(0.3)
        self.fc = nn.Linear(48, n_classes)

    def forward(self, x):
        x = self.features(x).flatten(1)
        return self.fc(self.dropout(x))


if __name__ == "__main__":
    m = TinyAudioCNN()
    print(sum(p.numel() for p in m.parameters()), "parámetros")
