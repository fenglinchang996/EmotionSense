from pathlib import Path

import sentence_transformers
import torch
from sentence_transformers import SentenceTransformer

from utils.device import get_device
from utils.hashing import file_sha256, jsonl_sha256

MODEL_ID = "google/embeddinggemma-2"
MODEL_REVISION = "914f7f89142e33e77833254d9c9b90c3cef7303b"
TEXT_ONLY_MODEL_PATH = (
    Path(__file__).resolve().parents[1] / "artifacts" / "embeddinggemma-2-text"
)
CLASSIFICATION_PROMPT = "task: classification | query: "
NORMALIZE_EMBEDDINGS = True


def encoder_sha256() -> str:
    paths = sorted(
        path
        for path in TEXT_ONLY_MODEL_PATH.rglob("*")
        if path.is_file() and path.suffix in {".json", ".safetensors"}
    )
    if not paths:
        raise FileNotFoundError(f"Cannot find encoder file: {TEXT_ONLY_MODEL_PATH}")

    return jsonl_sha256(
        {
            "path": path.relative_to(TEXT_ONLY_MODEL_PATH).as_posix(),
            "sha256": file_sha256(path),
        }
        for path in paths
    )


def get_encoder_metadata(dtype: torch.dtype = torch.float32) -> dict:
    return {
        "encoder_sha256": encoder_sha256(),
        "model_id": MODEL_ID,
        "model_revision": MODEL_REVISION,
        "sentence_transformers_version": sentence_transformers.__version__,
        "dtype": str(dtype).removeprefix("torch."),
    }


def get_embed_options(dim: int) -> dict:
    return {
        "prompt": CLASSIFICATION_PROMPT,
        "truncate_dim": dim,
        "normalize_embeddings": NORMALIZE_EMBEDDINGS,
    }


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
        **get_embed_options(dim),
        batch_size=batch_size,
        convert_to_tensor=True,
        show_progress_bar=show_progress_bar,
    ).to("cpu")


if __name__ == "__main__":
    export_encoder()
