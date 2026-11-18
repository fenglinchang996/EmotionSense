from pathlib import Path

import torch
from sentence_transformers import SentenceTransformer

from utils.embeddinggemma import embed
from utils.hashing import jsonl_sha256

from .common import ARTIFACTS_DIR


def vector_cache_path(split_name: str) -> Path:
    return ARTIFACTS_DIR / f"short_text_{split_name}_vector.pt"


def load_vectors(split_name: str, metadata: dict) -> torch.Tensor:
    path = vector_cache_path(split_name)
    cached = torch.load(path, map_location="cpu", weights_only=True)
    if cached.get("metadata") != metadata:
        raise ValueError(f"The cache of vectors need to be updated：{path}")
    print(f"Loaded cached vectors: {path}")
    return cached["vectors"]


def get_vector_metadata(
    texts: list[str], encoder_metadata: dict, embed_options: dict
) -> dict:
    return {
        "texts_sha256": jsonl_sha256(texts),
        "encoder": encoder_metadata,
        "embedding": embed_options,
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


def build_vectors(
    split_name: str,
    texts: list[str],
    encoder: SentenceTransformer,
    metadata: dict,
    *,
    dim: int,
    batch_size: int,
) -> torch.Tensor:
    vectors = get_vectors(
        texts,
        encoder,
        dim=dim,
        batch_size=batch_size,
        show_progress_bar=True,
    )
    path = vector_cache_path(split_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"metadata": metadata, "vectors": vectors}, path)
    print(f"Saved vectors: {path}")
    return vectors
