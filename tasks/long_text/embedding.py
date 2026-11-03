import torch
from sentence_transformers import SentenceTransformer

from utils import get_device
from utils.embeddinggemma import CLASSIFICATION_PROMPT, MODEL_ID, MODEL_REVISION


def load_encoder() -> SentenceTransformer:
    encoder = SentenceTransformer(
        MODEL_ID,
        revision=MODEL_REVISION,
        device=get_device(),
        config_kwargs={"vision_config": None, "audio_config": None},
        model_kwargs={"dtype": torch.float32},
    )
    return encoder


def get_vectors(
    rows: list[dict],
    encoder: SentenceTransformer,
    dim: int,
    batch_size: int,
    show_progress_bar: bool = False,
) -> list[torch.Tensor]:
    texts = []
    lengths = []

    for row in rows:
        units = row["units"]
        lengths.append(len(units))

        for unit in units:
            texts.append(unit["text"])

    vectors = encoder.encode(
        texts,
        prompt=CLASSIFICATION_PROMPT,
        batch_size=batch_size,
        truncate_dim=dim,
        normalize_embeddings=True,
        convert_to_tensor=True,
        show_progress_bar=show_progress_bar,
    ).to("cpu")

    return list(torch.split(vectors, lengths))
