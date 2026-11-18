import torch
from sentence_transformers import SentenceTransformer

from tasks.short_text.common import get_checkpoint_path, load_config
from tasks.short_text.embedding import get_vectors
from tasks.short_text.model import Classifier
from utils.device import get_device
from utils.embeddinggemma import load_encoder


class Predictor:
    def __init__(
        self, config: dict | None = None, *, encoder: SentenceTransformer | None = None
    ) -> None:
        config = load_config() if config is None else config

        self.device = torch.device(get_device())
        self.checkpoint_path = get_checkpoint_path(config)

        checkpoint = torch.load(
            self.checkpoint_path, map_location="cpu", weights_only=True
        )
        self.labels = checkpoint["mapping"]["target_labels"]
        self.dim = checkpoint["model_config"]["dim"]

        self.model = Classifier(**checkpoint["model_config"])
        self.model.load_state_dict(checkpoint["model_state"])
        self.model = self.model.to(self.device)
        self.model.eval()

        self.encoder = encoder if encoder is not None else load_encoder()

    @torch.inference_mode()
    def predict(self, text: str) -> list[dict]:
        text = text.strip()
        if not text:
            return []

        vectors = get_vectors([text], self.encoder, dim=self.dim).to(self.device)

        scores = self.model(vectors).sigmoid()[0].cpu()
        ranked = sorted(
            zip(self.labels, scores.tolist()), key=lambda item: item[1], reverse=True
        )

        return [{"label": label, "score": score} for label, score in ranked]


def main():
    config = load_config()
    print("Loading model...")
    predictor = Predictor(config)
    print(f"Model loaded from {predictor.checkpoint_path}")
    threshold = config["evaluate"]["threshold"]

    while True:
        print("請輸入短文本（輸入 quit 離開）： ", end="", flush=True)
        text = input()
        if text == "quit":
            break
        predictions = predictor.predict(text)
        matched = [
            f"{item['label']}: {item['score']:.3f}"
            for item in predictions
            if item["score"] >= threshold
        ]
        print(text)
        print(" | ".join(matched) if matched else "None")


if __name__ == "__main__":
    main()
