import torch
from sentence_transformers import SentenceTransformer

from tasks.short_text.common import get_checkpoint_path, load_config
from tasks.short_text.model import Classifier
from utils.embeddinggemma import embed, load_encoder


class Predictor:
    def __init__(
        self,
        config: dict | None = None,
        *,
        encoder: SentenceTransformer | None = None,
        device: str | torch.device = "cpu",
    ) -> None:
        config = load_config() if config is None else config

        self.device = torch.device(device)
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

        self.encoder = encoder

    @torch.inference_mode()
    def predict_vector(self, vector: torch.Tensor) -> list[dict]:
        if not (vector.ndim == 1 and vector.shape[0] == self.dim):
            raise ValueError(
                f"Expected vector of shape ({self.dim},), got {tuple(vector.shape)}"
            )
        if not torch.isfinite(vector).all():
            raise ValueError("Vector contains non-finite values")

        vectors = vector.unsqueeze(0).to(dtype=torch.float32, device=self.device)

        scores = self.model(vectors).sigmoid()[0].cpu()
        ranked = sorted(
            zip(self.labels, scores.tolist()), key=lambda item: item[1], reverse=True
        )

        return [{"label": label, "score": score} for label, score in ranked]

    @torch.inference_mode()
    def predict_text(self, text: str) -> list[dict]:
        if self.encoder is None:
            raise RuntimeError("Encoder is not loaded")

        text = text.strip()
        if not text:
            return []

        vector = embed([text], self.encoder, dim=self.dim)[0]

        return self.predict_vector(vector)


def main():
    config = load_config()
    print("Loading model...")
    encoder = load_encoder()
    predictor = Predictor(config, encoder=encoder)
    print(f"Model loaded from {predictor.checkpoint_path}")
    threshold = config["evaluate"]["threshold"]

    while True:
        print("請輸入短文本（輸入 quit 離開）： ", end="", flush=True)
        text = input()
        if text == "quit":
            break
        predictions = predictor.predict_text(text)
        matched = [
            f"{item['label']}: {item['score']:.3f}"
            for item in predictions
            if item["score"] >= threshold
        ]
        print(text)
        print(" | ".join(matched) if matched else "None")


if __name__ == "__main__":
    main()
