import argparse
from collections.abc import Sequence

import torch
from sentence_transformers import SentenceTransformer

from tasks.long_text.data import encode_speaker_ids
from utils.embeddinggemma import embed, load_encoder

from .common import ROOT, load_config
from .model import build_model


class Predictor:
    def __init__(
        self,
        config: dict,
        *,
        encoder: SentenceTransformer | None = None,
        device: str | torch.device = "cpu",
    ) -> None:
        self.device = torch.device(device)
        self.checkpoint_path = ROOT / config["predict"]["checkpoint"]

        checkpoint = torch.load(
            self.checkpoint_path, map_location="cpu", weights_only=True
        )
        self.labels = checkpoint["mapping"]["target_labels"]
        self.dim = checkpoint["model_config"]["dim"]
        self.batch_size = checkpoint["embedding_config"]["batch_size"]

        self.model = build_model(checkpoint["model_type"], checkpoint["model_config"])
        self.model.load_state_dict(checkpoint["model_state"])
        self.model = self.model.to(self.device)
        self.model.eval()

        self.encoder = encoder

    @torch.inference_mode()
    def predict_vectors(
        self, vectors: torch.Tensor, *, speakers: Sequence[str | int] | None = None
    ) -> list[list[dict]]:
        if not (vectors.ndim == 2 and vectors.shape[1] == self.dim):
            raise ValueError(
                f"Expected vectors of shape (N, {self.dim}), got {tuple(vectors.shape)}"
            )
        if vectors.shape[0] == 0:
            if speakers:
                raise ValueError("speakers must match the number of vectors")
            return []
        if not torch.isfinite(vectors).all():
            raise ValueError("Vectors contain non-finite values")
        if speakers is not None:
            if len(speakers) != vectors.shape[0]:
                raise ValueError("speakers must match the number of vectors")
            if any(speaker is None for speaker in speakers):
                raise ValueError("speakers contains missing value")

        inputs = vectors.unsqueeze(0).to(dtype=torch.float32, device=self.device)
        input_mask = torch.ones(inputs.shape[:2], dtype=torch.bool, device=self.device)
        if speakers is None:
            encoded_speakers = torch.zeros(
                inputs.shape[:2], dtype=torch.long, device=self.device
            )
        else:
            encoded_speakers = encode_speaker_ids(speakers).unsqueeze(0).to(self.device)

        scores = (
            self.model(inputs, input_mask, speakers=encoded_speakers).sigmoid()[0].cpu()
        )

        results = []
        for unit_scores in scores:
            ranked = sorted(
                zip(self.labels, unit_scores.tolist()),
                key=lambda item: item[1],
                reverse=True,
            )
            results.append(
                [{"label": label, "score": score} for label, score in ranked]
            )

        return results

    @torch.inference_mode()
    def predict_texts(
        self, texts: list[str], *, speakers: Sequence[str] | None = None
    ) -> list[dict]:
        if self.encoder is None:
            raise RuntimeError("Encoder is not loaded")

        if not texts:
            if speakers:
                raise ValueError("speakers must match the number of vectors")
            return []

        vectors = embed(
            texts, self.encoder, dim=self.dim, batch_size=self.batch_size
        )

        predictions_list = self.predict_vectors(vectors, speakers=speakers)

        results = []
        for line, speaker, predictions in zip(
            texts,
            speakers if speakers is not None else [None] * len(texts),
            predictions_list,
        ):
            results.append(
                {"text": line, "speaker": speaker, "predictions": predictions}
            )

        return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("article", "dialogue"))
    args = parser.parse_args()

    config = load_config(args.mode)

    print("請輸入文字，每行一個 unit；輸入空白行開始預測：")

    texts = []
    while True:
        text = input()
        if not text.strip():
            break
        texts.append(text)

    print("正在載入模型……")
    encoder = load_encoder()
    predictor = Predictor(config, encoder=encoder)
    results = predictor.predict_texts(texts)

    print(f"Checkpoint: {predictor.checkpoint_path}")
    threshold = config["predict"]["threshold"]

    for result in results:
        predictions = [
            f"{item['label']}: {item["score"]:.3f}"
            for item in result["predictions"]
            if item["score"] >= threshold
        ]
        print(f"{result['text']}")
        print("、".join(predictions) if predictions else "None")


if __name__ == "__main__":
    main()
