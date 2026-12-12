import csv
import json
import time
from pathlib import Path

import joblib

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

DATA_PATH = Path("data/intent/queries.csv")
MODEL_PATH = Path("models/intent_baseline.joblib")
RESULT_PATH = Path("data/intent/baseline_results.json")

SEED = 42


def load_dataset():

    with DATA_PATH.open(
        encoding="utf-8"
    ) as file:
        return list(csv.DictReader(file))


def get_split(rows, split):

    subset = [
        row for row in rows
        if row["split"] == split
    ]

    queries = [row["query"] for row in subset]
    labels = [row["intent"] for row in subset]

    return queries, labels


def main():

    rows = load_dataset()

    X_train, y_train = get_split(rows, "train")
    X_val, y_val = get_split(rows, "validation")

    labels = sorted(set(y_train))

    print("Training queries:", len(X_train))
    print("Validation queries:", len(X_val))
    print("Classes:", labels)

    model = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                sublinear_tf=True,
                min_df=1,
                token_pattern=r"(?u)\b\w+(?:[.-]\w+)*\b",
            )
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                random_state=SEED,
            )
        ),
    ])

    print("\nTraining baseline...")

    start = time.perf_counter()

    model.fit(X_train, y_train)

    training_time = time.perf_counter() - start

    start = time.perf_counter()

    predictions = model.predict(X_val)

    inference_time = time.perf_counter() - start

    results = {
        "model": "TF-IDF + Logistic Regression",
        "evaluation_split": "validation",
        "training_samples": len(X_train),
        "evaluation_samples": len(X_val),
        "accuracy": float(
            accuracy_score(y_val, predictions)
        ),
        "macro_precision": float(
            precision_score(
                y_val, predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "macro_recall": float(
            recall_score(
                y_val, predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "macro_f1": float(
            f1_score(
                y_val, predictions,
                average="macro",
                zero_division=0,
            )
        ),
        "training_seconds": training_time,
        "batch_inference_seconds": inference_time,
        "batch_average_ms_per_query":
            inference_time / len(X_val) * 1000,
        "vocabulary_size": len(
            model.named_steps["tfidf"].vocabulary_
        ),
        "labels": labels,
        "confusion_matrix": confusion_matrix(
            y_val, predictions, labels=labels
        ).tolist(),
        "misclassifications": [
            {
                "query": query,
                "expected": expected,
                "predicted": str(predicted),
            }
            for query, expected, predicted in zip(
                X_val, y_val, predictions
            )
            if expected != predicted
        ],
    }

    MODEL_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    joblib.dump(model, MODEL_PATH)

    results["model_size_bytes"] = (
        MODEL_PATH.stat().st_size
    )

    with RESULT_PATH.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(results, file, indent=2)

    print("\n=== VALIDATION RESULTS ===")

    print(f"Accuracy: {results['accuracy']:.4f}")
    print(f"Macro precision: {results['macro_precision']:.4f}")
    print(f"Macro recall: {results['macro_recall']:.4f}")
    print(f"Macro F1: {results['macro_f1']:.4f}")

    print("\nClassification report:")

    print(classification_report(
        y_val,
        predictions,
        labels=labels,
        zero_division=0,
    ))

    print("Confusion matrix:")
    print(confusion_matrix(
        y_val, predictions, labels=labels
    ))

    print("\nVocabulary size:",
          results["vocabulary_size"])

    print(f"Training time: {training_time:.4f} s")

    print(
        "Batch average inference time:",
        f"{results['batch_average_ms_per_query']:.4f} ms/query"
    )

    print(
        "Model size:",
        f"{results['model_size_bytes'] / 1024:.2f} KiB"
    )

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
