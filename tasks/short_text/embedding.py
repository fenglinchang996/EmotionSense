import json
from hashlib import sha256

import sentence_transformers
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


def get_vector_metadata(texts: list[str], dim: int) -> dict:
    encoded = json.dumps(texts, ensure_ascii=False, separators=(",", ":")).encode()
    return {
        "texts_sha256": sha256(encoded).hexdigest(),
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "sentence_transformers_version": sentence_transformers.__version__,
        "prompt": CLASSIFICATION_PROMPT,
        "dim": dim,
        "dtype": "float32",
        "normalize_embeddings": True,
    }


def get_vectors(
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
