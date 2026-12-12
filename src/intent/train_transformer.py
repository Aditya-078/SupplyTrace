import csv
import json
import random
import time
from pathlib import Path

import numpy as np
import torch

from torch.utils.data import Dataset, DataLoader

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
)

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

MODEL_NAME = "distilbert-base-uncased"

DATA_PATH = Path("data/intent/queries.csv")
MODEL_PATH = Path("models/intent_distilbert")
RESULT_PATH = Path("data/intent/transformer_results.json")

SEED = 42
MAX_LENGTH = 64
BATCH_SIZE = 16
EPOCHS = 3
LEARNING_RATE = 2e-5

LABELS = [
    "exact_lookup",
    "semantic_search",
    "temporal_search",
    "relationship_search",
    "multi_step",
    "unsupported",
]

LABEL2ID = {
    label: i for i, label in enumerate(LABELS)
}

ID2LABEL = {
    i: label for label, i in LABEL2ID.items()
}


class IntentDataset(Dataset):

    def __init__(self, rows, tokenizer):

        self.encodings = tokenizer(
            [row["query"] for row in rows],
            truncation=True,
            padding="max_length",
            max_length=MAX_LENGTH,
            return_tensors="pt",
        )

        self.labels = torch.tensor(
            [LABEL2ID[row["intent"]] for row in rows],
            dtype=torch.long,
        )

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):

        item = {
            key: value[index]
            for key, value in self.encodings.items()
        }

        item["labels"] = self.labels[index]

        return item


def evaluate(model, loader, device):

    model.eval()

    predictions = []
    actual = []
    total_loss = 0

    with torch.inference_mode():

        for batch in loader:

            batch = {
                key: value.to(device)
                for key, value in batch.items()
            }

            output = model(**batch)

            total_loss += (
                output.loss.item()
                * batch["labels"].size(0)
            )

            predicted = output.logits.argmax(dim=1)

            predictions.extend(
                predicted.cpu().tolist()
            )

            actual.extend(
                batch["labels"].cpu().tolist()
            )

    return {
        "loss": total_loss / len(actual),
        "accuracy": float(
            accuracy_score(actual, predictions)
        ),
        "macro_precision": float(
            precision_score(
                actual, predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "macro_recall": float(
            recall_score(
                actual, predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "macro_f1": float(
            f1_score(
                actual, predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "actual": actual,
        "predictions": predictions,
    }


def main():

    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available")

    torch.cuda.manual_seed_all(SEED)

    device = torch.device("cuda")

    print("Device:", device)
    print("GPU:", torch.cuda.get_device_name(0))

    with DATA_PATH.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    train_rows = [
        row for row in rows
        if row["split"] == "train"
    ]

    val_rows = [
        row for row in rows
        if row["split"] == "validation"
    ]

    print("Training queries:", len(train_rows))
    print("Validation queries:", len(val_rows))

    print("\nLoading tokenizer and pretrained model...")

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME
    )

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=len(LABELS),
        label2id=LABEL2ID,
        id2label=ID2LABEL,
    ).to(device)

    train_dataset = IntentDataset(
        train_rows, tokenizer
    )

    val_dataset = IntentDataset(
        val_rows, tokenizer
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        generator=torch.Generator().manual_seed(SEED),
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
    )

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
    )

    MODEL_PATH.mkdir(
        parents=True, exist_ok=True
    )

    history = []
    best_f1 = -1
    best_epoch = None

    torch.cuda.reset_peak_memory_stats()

    start = time.perf_counter()

    for epoch in range(1, EPOCHS + 1):

        model.train()
        total_loss = 0

        epoch_start = time.perf_counter()

        for batch in train_loader:

            batch = {
                key: value.to(device)
                for key, value in batch.items()
            }

            optimizer.zero_grad()

            output = model(**batch)

            loss = output.loss

            loss.backward()

            optimizer.step()

            total_loss += (
                loss.item()
                * batch["labels"].size(0)
            )

        train_loss = total_loss / len(train_dataset)

        metrics = evaluate(
            model, val_loader, device
        )

        epoch_time = (
            time.perf_counter() - epoch_start
        )

        epoch_result = {
            "epoch": epoch,
            "train_loss": train_loss,
            "validation_loss": metrics["loss"],
            "validation_accuracy": metrics["accuracy"],
            "validation_macro_f1": metrics["macro_f1"],
            "epoch_seconds": epoch_time,
        }

        history.append(epoch_result)

        print(f"\n=== EPOCH {epoch}/{EPOCHS} ===")

        print(f"Training loss: {train_loss:.4f}")
        print(f"Validation loss: {metrics['loss']:.4f}")
        print(f"Validation accuracy: {metrics['accuracy']:.4f}")
        print(f"Validation macro F1: {metrics['macro_f1']:.4f}")
        print(f"Epoch time: {epoch_time:.2f} s")

        if metrics["macro_f1"] > best_f1:

            best_f1 = metrics["macro_f1"]
            best_epoch = epoch

            model.save_pretrained(MODEL_PATH)
            tokenizer.save_pretrained(MODEL_PATH)

            print("Best checkpoint saved")

    training_time = time.perf_counter() - start

    peak_memory = (
        torch.cuda.max_memory_allocated()
        / 1024**3
    )

    del model, optimizer
    torch.cuda.empty_cache()

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_PATH
    ).to(device)

    metrics = evaluate(
        model, val_loader, device
    )

    actual = [
        ID2LABEL[i] for i in metrics["actual"]
    ]

    predictions = [
        ID2LABEL[i] for i in metrics["predictions"]
    ]

    report_labels = sorted(LABELS)

    matrix = confusion_matrix(
        actual,
        predictions,
        labels=report_labels,
    )

    model_size = sum(
        file.stat().st_size
        for file in MODEL_PATH.rglob("*")
        if file.is_file()
    )

    results = {
        "model": MODEL_NAME,
        "evaluation_split": "validation",
        "training_samples": len(train_rows),
        "evaluation_samples": len(val_rows),
        "best_epoch": best_epoch,
        "accuracy": metrics["accuracy"],
        "macro_precision": metrics["macro_precision"],
        "macro_recall": metrics["macro_recall"],
        "macro_f1": metrics["macro_f1"],
        "training_seconds": training_time,
        "peak_gpu_allocated_gib": peak_memory,
        "model_size_bytes": model_size,
        "labels": report_labels,
        "confusion_matrix": matrix.tolist(),
        "training_history": history,
        "misclassifications": [
            {
                "query": row["query"],
                "expected": expected,
                "predicted": predicted,
            }
            for row, expected, predicted in zip(
                val_rows, actual, predictions
            )
            if expected != predicted
        ],
    }

    with RESULT_PATH.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(results, file, indent=2)

    print("\n=== FINAL VALIDATION RESULTS ===")

    print("Best epoch:", best_epoch)
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Macro precision: {metrics['macro_precision']:.4f}")
    print(f"Macro recall: {metrics['macro_recall']:.4f}")
    print(f"Macro F1: {metrics['macro_f1']:.4f}")

    print("\nClassification report:")

    print(classification_report(
        actual,
        predictions,
        labels=report_labels,
        zero_division=0,
    ))

    print("Confusion matrix:")
    print(matrix)

    print(f"\nTraining time: {training_time:.2f} s")
    print(f"Peak GPU allocated memory: {peak_memory:.2f} GiB")
    print(f"Model size: {model_size / 1024**2:.2f} MiB")

    print("\n=== MISCLASSIFIED QUERIES ===")

    for item in results["misclassifications"][:10]:

        print("\nQuery:", item["query"])
        print("Expected:", item["expected"])
        print("Predicted:", item["predicted"])

    print("\nTotal misclassifications:",
          len(results["misclassifications"]))

    print("\nModel saved:", MODEL_PATH)
    print("Results saved:", RESULT_PATH)


if __name__ == "__main__":
    main()
