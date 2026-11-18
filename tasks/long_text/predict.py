import torch
from sentence_transformers import SentenceTransformer

from utils.device import get_device
from utils.embeddinggemma import load_encoder

from .common import get_checkpoint_path, load_config
from .embedding import get_vectors
from .model import SequenceClassifier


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
        self.batch_size = checkpoint["embedding_config"]["batch_size"]

        self.model = SequenceClassifier(**checkpoint["model_config"])
        self.model.load_state_dict(checkpoint["model_state"])
        self.model = self.model.to(self.device)
        self.model.eval()

        self.encoder = encoder if encoder is not None else load_encoder()

    @torch.inference_mode()
    def predict(self, text: str) -> list[dict]:
        texts = [line.strip() for line in text.splitlines() if line.strip()]
        if not texts:
            return []

        rows = [{"units": [{"text": line} for line in texts]}]

        first_sequence_vectors = get_vectors(
            rows, self.encoder, dim=self.dim, batch_size=self.batch_size
        )[0]

        inputs = first_sequence_vectors.unsqueeze(0).to(self.device)
        input_mask = torch.ones(inputs.shape[:2], dtype=torch.bool, device=self.device)

        scores = self.model(inputs, input_mask).sigmoid()[0].cpu()

        results = []
        for line, unit_scores in zip(texts, scores):
            ranked = sorted(
                zip(self.labels, unit_scores.tolist()),
                key=lambda item: item[1],
                reverse=True,
            )
            predictions = [{"label": label, "score": score} for label, score in ranked]
            results.append({"text": line, "predictions": predictions})

        return results


def main():
    print("請輸入文字，每行一個 unit；輸入空白行開始預測：")

    lines = []
    while True:
        line = input()
        if not line.strip():
            break
        lines.append(line)

    text = "\n".join(lines)

    print("正在載入模型……")
    config = load_config()
    predictor = Predictor(config)
    results = predictor.predict(text)

    print(f"Checkpoint: {predictor.checkpoint_path}")
    threshold = config["evaluate"]["threshold"]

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
