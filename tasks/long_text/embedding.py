import torch
from sentence_transformers import SentenceTransformer

from utils.embeddinggemma import embed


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
