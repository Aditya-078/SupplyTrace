import csv
import json
import sys
import time
import statistics
from pathlib import Path

import joblib
import torch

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

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "retrieval")
)

from adaptive import route_query

DATA_PATH = Path("data/intent/queries.csv")
BASELINE_PATH = Path("models/intent_baseline.joblib")
TRANSFORMER_PATH = Path("models/intent_distilbert")
RESULT_PATH = Path("data/intent/test_comparison.json")

LABELS = sorted([
    "exact_lookup",
    "semantic_search",
    "temporal_search",
    "relationship_search",
    "multi_step",
    "unsupported",
])

ROUTE_MAPPING = {
    "bm25": "exact_lookup",
    "hybrid": "semantic_search",
    "temporal": "temporal_search",
    "relationship": "relationship_search",
}

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


def evaluate(name, predict, queries, actual):

    # Warm-up: excluded from latency measurements
    for query in queries[:5]:
        predict(query)

    predictions = []
    latencies = []

    for query in queries:

        start = time.perf_counter()

        prediction = predict(query)

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        predictions.append(prediction)
        latencies.append(elapsed)

    results = {
        "model": name,
        "test_samples": len(queries),
        "accuracy": float(
            accuracy_score(actual, predictions)
        ),
        "macro_precision": float(
            precision_score(
                actual, predictions,
                labels=LABELS,
                average="macro",
                zero_division=0,
            )
        ),
        "macro_recall": float(
            recall_score(
                actual, predictions,
                labels=LABELS,
                average="macro",
                zero_division=0,
            )
        ),
        "macro_f1": float(
            f1_score(
                actual, predictions,
                labels=LABELS,
                average="macro",
                zero_division=0,
            )
        ),
        "mean_latency_ms": statistics.mean(latencies),
        "median_latency_ms": statistics.median(latencies),
        "labels": LABELS,
        "confusion_matrix": confusion_matrix(
            actual, predictions, labels=LABELS
        ).tolist(),
        "classification_report": classification_report(
            actual, predictions,
            labels=LABELS,
            zero_division=0,
            output_dict=True,
        ),
        "misclassifications": [
            {
                "query": query,
                "expected": expected,
                "predicted": predicted,
            }
            for query, expected, predicted in zip(
                queries, actual, predictions
            )
            if expected != predicted
        ],
    }

    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)

    print(f"Accuracy: {results['accuracy']:.4f}")
    print(f"Macro precision: {results['macro_precision']:.4f}")
    print(f"Macro recall: {results['macro_recall']:.4f}")
    print(f"Macro F1: {results['macro_f1']:.4f}")

    print(
        f"Mean latency: "
        f"{results['mean_latency_ms']:.4f} ms"
    )

    print(
        f"Median latency: "
        f"{results['median_latency_ms']:.4f} ms"
    )

    print("\nClassification report:")

    print(classification_report(
        actual,
        predictions,
        labels=LABELS,
        zero_division=0,
    ))

    print("Confusion matrix:")

    print(confusion_matrix(
        actual,
        predictions,
        labels=LABELS,
    ))

    print("\nMisclassified queries:")

    for item in results["misclassifications"][:10]:

        print("\nQuery:", item["query"])
        print("Expected:", item["expected"])
        print("Predicted:", item["predicted"])

    print(
        "\nTotal errors:",
        len(results["misclassifications"])
    )

    return results


def main():

    with DATA_PATH.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    test_rows = [
        row for row in rows
        if row["split"] == "test"
    ]

    queries = [row["query"] for row in test_rows]
    actual = [row["intent"] for row in test_rows]

    assert len(queries) == 90

    print("Test queries:", len(queries))
    print("Transformer device:", DEVICE)

    baseline = joblib.load(BASELINE_PATH)

    tokenizer = AutoTokenizer.from_pretrained(
        TRANSFORMER_PATH,
        local_files_only=True,
    )

    transformer = (
        AutoModelForSequenceClassification
        .from_pretrained(
            TRANSFORMER_PATH,
            local_files_only=True,
        )
        .to(DEVICE)
    )

    transformer.eval()

    def predict_rules(query):

        routing = route_query(query)

        return ROUTE_MAPPING[routing["route"]]

    def predict_baseline(query):

        return str(baseline.predict([query])[0])

    def predict_transformer(query):

        inputs = tokenizer(
            query,
            truncation=True,
            padding="max_length",
            max_length=64,
            return_tensors="pt",
        )

        inputs = {
            key: value.to(DEVICE)
            for key, value in inputs.items()
        }

        with torch.inference_mode():

            output = transformer(**inputs)

            predicted_id = (
                output.logits.argmax(dim=1).item()
            )

        return transformer.config.id2label[
            predicted_id
        ]

    results = []

    results.append(evaluate(
        "Existing rule-based router",
        predict_rules,
        queries,
        actual,
    ))

    results.append(evaluate(
        "TF-IDF + Logistic Regression",
        predict_baseline,
        queries,
        actual,
    ))

    results.append(evaluate(
        "Fine-tuned DistilBERT",
        predict_transformer,
        queries,
        actual,
    ))

    results[0]["device"] = "CPU"
    results[0]["model_size_bytes"] = None

    results[1]["device"] = "CPU"
    results[1]["model_size_bytes"] = (
        BASELINE_PATH.stat().st_size
    )

    results[2]["device"] = str(DEVICE)
    results[2]["model_size_bytes"] = sum(
        file.stat().st_size
        for file in TRANSFORMER_PATH.rglob("*")
        if file.is_file()
    )

    output = {
        "evaluation_split": "test",
        "test_samples": len(queries),
        "models": results,
    }

    with RESULT_PATH.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(output, file, indent=2)

    print("\n" + "=" * 85)
    print("FINAL TEST COMPARISON")
    print("=" * 85)

    print(
        f"{'Model':35}"
        f"{'Accuracy':>12}"
        f"{'Macro F1':>12}"
        f"{'Mean ms':>12}"
    )

    for result in results:

        print(
            f"{result['model']:35}"
            f"{result['accuracy']:>12.4f}"
            f"{result['macro_f1']:>12.4f}"
            f"{result['mean_latency_ms']:>12.4f}"
        )

    print("\nResults saved:", RESULT_PATH)


if __name__ == "__main__":
    main()
