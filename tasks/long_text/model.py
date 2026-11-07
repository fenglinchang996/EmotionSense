import torch
from torch import nn


def add_positional_encoding(
    x: torch.Tensor,
    base: float = 10000.0,
) -> torch.Tensor:
    length, dim = x.shape[-2:]

    positions = torch.arange(length, device=x.device, dtype=x.dtype)
    dimensions = torch.arange(0, dim, 2, device=x.device, dtype=x.dtype)

    angles = positions.unsqueeze(-1) / (base ** (dimensions / dim))

    encoding = x.new_zeros((length, dim))
    encoding[:, 0::2] = angles.sin()
    encoding[:, 1::2] = angles.cos()

    return x + encoding


class SequenceClassifier(nn.Module):
    def __init__(self, n_labels: int, dim: int, nhead=4, num_layers=2, dropout=0.2):
        super().__init__()

        self.input_norm = nn.LayerNorm(dim)
        self.encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(
                d_model=dim,
                nhead=nhead,
                dim_feedforward=dim * 4,
                dropout=dropout,
                activation="gelu",
                batch_first=True,
            ),
            num_layers=num_layers,
            enable_nested_tensor=False,
        )
        self.classifier = nn.Linear(dim, n_labels)

    def forward(self, x: torch.Tensor, input_mask: torch.Tensor):
        x = self.input_norm(x)
        x = add_positional_encoding(x)
        x = self.encoder(x, src_key_padding_mask=~input_mask)

        return self.classifier(x)
