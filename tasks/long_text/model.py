import torch
from torch import nn

torch.backends.mha.set_fastpath_enabled(False)


def add_positional_encoding(
    x: torch.Tensor,
    base: float = 10000.0,
    *,
    scale: float | torch.Tensor = 1.0,
) -> torch.Tensor:
    length, dim = x.shape[-2:]

    positions = torch.arange(length, device=x.device, dtype=x.dtype)
    dimensions = torch.arange(0, dim, 2, device=x.device, dtype=x.dtype)

    angles = positions.unsqueeze(-1) / (base ** (dimensions / dim))

    encoding = x.new_zeros((length, dim))
    encoding[:, 0::2] = angles.sin()
    encoding[:, 1::2] = angles.cos()

    return x + scale * encoding


def make_speaker_bias(speakers: torch.Tensor, head_bias: torch.Tensor) -> torch.Tensor:
    same_speaker = speakers.unsqueeze(2) == speakers.unsqueeze(1)

    self_mask = torch.eye(
        speakers.shape[1],
        dtype=torch.bool,
        device=speakers.device,
    )
    same_other = same_speaker & ~self_mask
    different_speaker = ~same_speaker

    same_bias = head_bias[:, 0].view(1, -1, 1, 1)
    different_bias = head_bias[:, 1].view(1, -1, 1, 1)

    bias = (
        same_other.unsqueeze(1) * same_bias
        + different_speaker.unsqueeze(1) * different_bias
    )

    return bias.flatten(0, 1)


class SequenceClassifier(nn.Module):
    def __init__(
        self,
        n_labels: int,
        dim: int,
        nhead=4,
        num_layers=2,
        dropout=0.2,
        position_scale: float = 1.0,
    ):
        super().__init__()

        self.position_scale = nn.Parameter(
            torch.tensor(position_scale, dtype=torch.float32)
        )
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

    def forward(
        self,
        x: torch.Tensor,
        input_mask: torch.Tensor,
        *,
        speakers: torch.Tensor | None = None,
    ):
        x = self.input_norm(x)
        x = add_positional_encoding(x, scale=self.position_scale)
        x = self.encoder(x, src_key_padding_mask=~input_mask)

        return self.classifier(x)


class SpeakerBiasClassifier(nn.Module):
    def __init__(
        self,
        n_labels: int,
        dim: int,
        nhead=4,
        num_layers=2,
        dropout=0.2,
        position_scale: float = 1.0,
    ):
        super().__init__()

        self.position_scale = nn.Parameter(
            torch.tensor(position_scale, dtype=torch.float32)
        )
        self.head_bias = nn.Parameter(torch.zeros(num_layers, nhead, 2))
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

    def forward(
        self,
        x: torch.Tensor,
        input_mask: torch.Tensor,
        *,
        speakers: torch.Tensor | None = None,
    ):
        if speakers is None:
            raise ValueError("speakers is required in SpeakerBiasClassifier")

        x = self.input_norm(x)
        x = add_positional_encoding(x, scale=self.position_scale)

        padding_mask = torch.zeros_like(input_mask, dtype=x.dtype).masked_fill(
            ~input_mask, float("-inf")
        )

        for layer, head_bias in zip(self.encoder.layers, self.head_bias, strict=True):
            attention_bias = make_speaker_bias(speakers, head_bias).to(dtype=x.dtype)
            x = layer(
                x,
                src_mask=attention_bias,
                src_key_padding_mask=padding_mask,
                is_causal=False,
            )

        return self.classifier(x)


def build_model(model_type: str, model_config: dict) -> nn.Module:
    if model_type == "baseline":
        return SequenceClassifier(**model_config)

    if model_type == "speaker_bias":
        return SpeakerBiasClassifier(**model_config)

    raise ValueError(f"Unknown model type: {model_type}")
