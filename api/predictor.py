import torch
from sentence_transformers import SentenceTransformer

from tasks.short_text.predict import predict as predict_scores


def predict(
    text: str, encoder: SentenceTransformer, head: torch.nn.Module, labels: list[str]
) -> list[tuple[str, float]]:
    return predict_scores(text, encoder, head, labels)
