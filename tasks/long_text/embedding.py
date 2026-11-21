from pathlib import Path

import torch
from sentence_transformers import SentenceTransformer

from utils.embeddinggemma import embed
from utils.hashing import jsonl_sha256


def vector_cache_path(vectors_dir: Path, split_name: str) -> Path:
    return vectors_dir / f"long_text_{split_name}_vectors.pt"


def load_vectors(
    vectors_dir: Path, split_name: str, metadata: dict
) -> list[torch.Tensor]:
    path = vector_cache_path(vectors_dir, split_name)
    cached = torch.load(path, map_location="cpu", weights_only=True)
    if cached.get("metadata") != metadata:
        raise ValueError(f"The cache of vectors need to be updated：{path}")
    print(f"Loaded cached vectors: {path}")
    return cached["vectors"]


def get_vector_metadata(
    rows: list[dict], encoder_metadata: dict, embed_options: dict
) -> dict:
    sequences = ([unit["text"] for unit in row["units"]] for row in rows)
    return {
        "texts_sha256": jsonl_sha256(sequences),
        "encoder": encoder_metadata,
        "embedding": embed_options,
    }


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

    vectors = embed(
        texts,
        encoder,
        dim,
        batch_size=batch_size,
        show_progress_bar=show_progress_bar,
    )

    return list(torch.split(vectors, lengths))


def build_vectors(
    vectors_dir: Path,
    split_name: str,
    rows: list[dict],
    encoder: SentenceTransformer,
    metadata: dict,
    *,
    dim: int,
    batch_size: int,
) -> list[torch.Tensor]:
    vectors = get_vectors(
        rows,
        encoder,
        dim=dim,
        batch_size=batch_size,
        show_progress_bar=True,
    )
    path = vector_cache_path(vectors_dir, split_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"metadata": metadata, "vectors": vectors}, path)
    print(f"Saved vectors: {path}")
    return vectors
