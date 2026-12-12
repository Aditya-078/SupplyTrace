from pathlib import Path

import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
)


ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = ROOT / "models" / "intent_distilbert"

MAX_LENGTH = 64


class IntentClassifier:

    def __init__(self):

        self.device = torch.device(
            "cuda" if torch.cuda.is_available()
            else "cpu"
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            MODEL_PATH,
            local_files_only=True,
        )

        self.model = (
            AutoModelForSequenceClassification
            .from_pretrained(
                MODEL_PATH,
                local_files_only=True,
            )
            .to(self.device)
        )

        self.model.eval()

    def predict(self, query):

        if not query.strip():

            return {
                "intent": "unsupported",
                "confidence": None,
                "method": "empty_input",
                "probabilities": {},
            }

        inputs = self.tokenizer(
            query,
            truncation=True,
            padding="max_length",
            max_length=MAX_LENGTH,
            return_tensors="pt",
        )

        inputs = {
            key: value.to(self.device)
            for key, value in inputs.items()
        }

        with torch.inference_mode():

            output = self.model(**inputs)

            probabilities = torch.softmax(
                output.logits,
                dim=1
            )[0]

        scores = probabilities.cpu().tolist()

        predicted_id = max(
            range(len(scores)),
            key=lambda i: scores[i]
        )

        label = self.model.config.id2label[
            predicted_id
        ]

        return {
            "intent": label,
            "confidence": scores[predicted_id],
            "method": "distilbert",
            "probabilities": {
                self.model.config.id2label[i]: score
                for i, score in enumerate(scores)
            },
        }
