"""Pinned EmbeddingGemma 2 encoding with separate 768d caches per prompt."""

import hashlib
import os
import time
from pathlib import Path

from .data import ROOT, source_hash

if "HF_HOME" not in os.environ and (ROOT / ".cache" / "huggingface").exists():
    os.environ["HF_HOME"] = str(ROOT / ".cache" / "huggingface")

import torch
from torch.nn import functional as F

OUTPUT = ROOT / "artifacts" / "goemotions"
CACHE_DIR = OUTPUT / "embeddings"
MODEL_ID = "google/embeddinggemma-2"
MODEL_REVISION = "914f7f89142e33e77833254d9c9b90c3cef7303b"
PROMPT = "task: classification | query: "
EMOTION_PROMPT = "task: emotion classification | query: "
MAX_LENGTH = 512
ENCODE_BATCH = 8
FULL_DIM = 768


def cache_metadata(split: str, rows: list[dict], prompt: str = PROMPT) -> dict:
    return {
        "source_sha256": source_hash(f"{split}.tsv"),
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "prompt": prompt,
        "dim": FULL_DIM,
        "max_length": MAX_LENGTH,
        "comment_ids": [row["id"] for row in rows],
    }


def _cache_path(split: str, prompt: str) -> Path:
    if prompt == PROMPT:
        return CACHE_DIR / f"{split}_768.pt"
    suffix = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8]
    return CACHE_DIR / f"{split}_768_{suffix}.pt"


def _read_cache(split: str, metadata: dict) -> torch.Tensor | None:
    path = _cache_path(split, metadata["prompt"])
    if not path.exists():
        return None
    saved = torch.load(path, map_location="cpu", weights_only=True)
    if saved["metadata"] != metadata:
        return None
    vectors = saved["vectors"]
    if (
        vectors.shape != (len(metadata["comment_ids"]), FULL_DIM)
        or not torch.isfinite(vectors).all()
    ):
        raise ValueError(f"Invalid embedding cache: {path}")
    return vectors


def _load_encoder():
    from transformers import AutoConfig, AutoModel, AutoTokenizer

    config = AutoConfig.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, vision_config=None, audio_config=None
    )
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=MODEL_REVISION)
    encoder = AutoModel.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, config=config, dtype=torch.float32
    ).eval()
    return tokenizer, encoder


def _embed(rows: list[dict], tokenizer, encoder, split: str, prompt: str) -> torch.Tensor:
    vectors = []
    started = time.monotonic()
    for start in range(0, len(rows), ENCODE_BATCH):
        batch = [prompt + row["text"] for row in rows[start : start + ENCODE_BATCH]]
        tokens = tokenizer(
            batch,
            padding=True,
            truncation=True,
            max_length=MAX_LENGTH,
            return_tensors="pt",
        )
        with torch.inference_mode():
            hidden = encoder(**tokens).last_hidden_state.float()
            mask = tokens["attention_mask"].unsqueeze(-1)
            pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1)
            vectors.append(F.normalize(pooled, p=2, dim=1))
        done = min(start + ENCODE_BATCH, len(rows))
        if done == len(rows) or done % 2000 == 0:
            print(
                f"{split}: embedded {done}/{len(rows)} in {time.monotonic() - started:.1f}s",
                flush=True,
            )
    result = torch.cat(vectors)
    if result.shape != (len(rows), FULL_DIM) or not torch.isfinite(result).all():
        raise ValueError(f"Invalid embeddings for {split}")
    return result


def get_vectors(
    splits: dict[str, list[dict]], dim: int, prompt: str = PROMPT
) -> dict[str, torch.Tensor]:
    if dim not in (256, 512, FULL_DIM):
        raise ValueError(f"Unsupported embedding dimension: {dim}")
    full = {}
    missing = {}
    for split, rows in splits.items():
        metadata = cache_metadata(split, rows, prompt)
        full[split] = _read_cache(split, metadata)
        if full[split] is None:
            missing[split] = metadata
    if missing:
        tokenizer, encoder = _load_encoder()
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        for split, metadata in missing.items():
            full[split] = _embed(splits[split], tokenizer, encoder, split, prompt)
            torch.save(
                {"metadata": metadata, "vectors": full[split]},
                _cache_path(split, prompt),
            )
        del encoder
    return {
        split: F.normalize(vectors[:, :dim], p=2, dim=1) if dim < FULL_DIM else vectors
        for split, vectors in full.items()
    }
