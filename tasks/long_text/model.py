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


def make_position_bias(
    length: int,
    head_bias: torch.Tensor,
) -> torch.Tensor:
    max_distance = (head_bias.shape[-1]) // 2
    positions = torch.arange(length, device=head_bias.device)

    relative_distance = positions.unsqueeze(0) - positions.unsqueeze(1)
    distance = relative_distance.clamp(-max_distance, max_distance)

    indices = torch.where(
        distance < 0,
        distance + max_distance,
        distance + max_distance - 1,
    )

    bias = head_bias[:, indices]
    return bias.masked_fill(relative_distance.unsqueeze(0) == 0, 0.0)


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
        use_position_encoding: bool = True,
        position_scale: float = 1.0,
        use_position_bias: bool = True,
        relative_position_max_distance: int = 16,
    ):
        super().__init__()

        self.position_scale = (
            nn.Parameter(torch.tensor(position_scale, dtype=torch.float32))
            if use_position_encoding
            else None
        )

        if use_position_bias and relative_position_max_distance < 1:
            raise ValueError("relative_position_max_distance must be at least 1")
        self.position_bias = (
            nn.Parameter(
                torch.zeros(num_layers, nhead, 2 * relative_position_max_distance)
            )
            if use_position_bias
            else None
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
        if self.position_scale is not None:
            x = add_positional_encoding(x, scale=self.position_scale)

        padding_mask = torch.zeros_like(input_mask, dtype=x.dtype).masked_fill(
            ~input_mask, float("-inf")
        )

        batch_size, length, _ = x.shape
        for layer_index, layer in enumerate(self.encoder.layers):
            attention_bias = None

            if self.position_bias is not None:
                position_bias = make_position_bias(
                    length, self.position_bias[layer_index]
                )
                attention_bias = position_bias.repeat(batch_size, 1, 1).to(
                    dtype=x.dtype
                )

            x = layer(
                x,
                src_mask=attention_bias,
                src_key_padding_mask=padding_mask,
                is_causal=False,
            )

        return self.classifier(x)


class SpeakerBiasClassifier(nn.Module):
    def __init__(
        self,
        n_labels: int,
        dim: int,
        nhead=4,
        num_layers=2,
        dropout=0.2,
        use_position_encoding: bool = True,
        position_scale: float = 1.0,
        use_position_bias: bool = True,
        relative_position_max_distance: int = 16,
    ):
        super().__init__()

        self.position_scale = (
            nn.Parameter(torch.tensor(position_scale, dtype=torch.float32))
            if use_position_encoding
            else None
        )

        if use_position_bias and relative_position_max_distance < 1:
            raise ValueError("relative_position_max_distance must be at least 1")
        self.position_bias = (
            nn.Parameter(
                torch.zeros(num_layers, nhead, 2 * relative_position_max_distance)
            )
            if use_position_bias
            else None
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
        if self.position_scale is not None:
            x = add_positional_encoding(x, scale=self.position_scale)

        padding_mask = torch.zeros_like(input_mask, dtype=x.dtype).masked_fill(
            ~input_mask, float("-inf")
        )

        batch_size, length, _ = x.shape
        for layer_index, (layer, head_bias) in enumerate(
            zip(self.encoder.layers, self.head_bias, strict=True)
        ):
            attention_bias = make_speaker_bias(speakers, head_bias)
            if self.position_bias is not None:
                position_bias = make_position_bias(
                    length, self.position_bias[layer_index]
                )
                attention_bias = attention_bias + position_bias.repeat(batch_size, 1, 1)
            x = layer(
                x,
                src_mask=attention_bias.to(dtype=x.dtype),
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
