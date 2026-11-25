import argparse

import torch
from sentence_transformers import SentenceTransformer

from tasks.long_text.data import encode_speaker_ids
from utils.device import get_device
from utils.embeddinggemma import load_encoder

from .common import ROOT, load_config
from .embedding import get_vectors
from .model import build_model


class Predictor:
    def __init__(
        self, config: dict, *, encoder: SentenceTransformer | None = None
    ) -> None:
        self.device = torch.device(get_device())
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

        self.encoder = encoder if encoder is not None else load_encoder()

    @torch.inference_mode()
    def predict(
        self, texts: list[str], *, speakers: list[str] | None = None
    ) -> list[dict]:
        if not texts:
            return []

        if speakers is not None:
            if len(speakers) != len(texts):
                raise ValueError("speakers must match the number of non-empty lines")
            if any(speaker is None for speaker in speakers):
                raise ValueError("dialogue contains missing speaker")

        rows = [{"units": [{"text": line} for line in texts]}]

        first_sequence_vectors = get_vectors(
            rows, self.encoder, dim=self.dim, batch_size=self.batch_size
        )[0]

        inputs = first_sequence_vectors.unsqueeze(0).to(self.device)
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
        for line, speaker, unit_scores in zip(
            texts, speakers if speakers is not None else [None] * len(texts), scores
        ):
            ranked = sorted(
                zip(self.labels, unit_scores.tolist()),
                key=lambda item: item[1],
                reverse=True,
            )
            predictions = [{"label": label, "score": score} for label, score in ranked]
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
    predictor = Predictor(config)
    results = predictor.predict(texts)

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
