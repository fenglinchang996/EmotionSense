import json
from hashlib import sha256

import sentence_transformers
import torch
from sentence_transformers import SentenceTransformer

from utils.embeddinggemma import CLASSIFICATION_PROMPT, MODEL_ID, MODEL_REVISION, embed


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

    return embed(
        texts,
        encoder,
        dim,
        batch_size=batch_size,
        show_progress_bar=show_progress_bar,
    )
