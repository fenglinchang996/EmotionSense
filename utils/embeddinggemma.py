from pathlib import Path

import torch
from sentence_transformers import SentenceTransformer

from utils.device import get_device

MODEL_ID = "google/embeddinggemma-2"
MODEL_REVISION = "914f7f89142e33e77833254d9c9b90c3cef7303b"
TEXT_ONLY_MODEL_PATH = (
    Path(__file__).resolve().parents[1] / "artifacts" / "embeddinggemma-2-text"
)
CLASSIFICATION_PROMPT = "task: classification | query: "


def export_encoder():
    model = SentenceTransformer(
        MODEL_ID,
        revision=MODEL_REVISION,
        device="cpu",
        config_kwargs={"vision_config": None, "audio_config": None},
        model_kwargs={"dtype": "auto"},
    )

    model.save_pretrained(str(TEXT_ONLY_MODEL_PATH))
    print(f"Exports text-only model to {TEXT_ONLY_MODEL_PATH}")


def load_encoder(dtype: torch.dtype = torch.float32) -> SentenceTransformer:
    return SentenceTransformer(
        str(TEXT_ONLY_MODEL_PATH),
        device=get_device(),
        model_kwargs={"dtype": dtype},
    )


def embed(
    texts: list[str],
    encoder: SentenceTransformer,
    dim: int,
    batch_size: int = 64,
    show_progress_bar: bool = False,
) -> torch.Tensor:

    return encoder.encode(
        texts,
        prompt=CLASSIFICATION_PROMPT,
        batch_size=batch_size,
        truncate_dim=dim,
        normalize_embeddings=True,
        convert_to_tensor=True,
        show_progress_bar=show_progress_bar,
    ).to("cpu")


if __name__ == "__main__":
    export_encoder()
