
import sqlite3
from pathlib import Path
from collections import Counter

import joblib
from clean_text import remove_field_labels

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


DB_PATH = Path("data/processed/supplytrace.db")
MODEL_PATH = Path("models/document_classifier_cleaned.joblib")

# Load the same eligible records as the original baseline.
with sqlite3.connect(DB_PATH) as conn:
    rows = conn.execute("""
        SELECT text, source_type
        FROM documents
        WHERE source_type IN ('drug_recall', 'drug_shortage')
          AND text IS NOT NULL
          AND LENGTH(TRIM(text)) > 0
          AND duplicate_of IS NULL
    """).fetchall()

texts = [row[0] for row in rows]
labels = [row[1] for row in rows]

# Same random state and stratification as baseline A.
X_train, X_test, y_train, y_test = train_test_split(
    texts,
    labels,
    test_size=0.20,
    random_state=42,
    stratify=labels,
)

# Apply identical cleaning to training and test documents.
X_train_clean = [remove_field_labels(t) for t in X_train]
X_test_clean = [remove_field_labels(t) for t in X_test]

pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        max_features=20000,
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
    )),
    ("classifier", LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=42,
    )),
])

print("Training documents:", len(X_train_clean))
print("Test documents:", len(X_test_clean))
print("Training distribution:", dict(Counter(y_train)))

print("\nTraining cleaned-text classifier...")
pipeline.fit(X_train_clean, y_train)

predictions = pipeline.predict(X_test_clean)

print("\nCLEANED MODEL CLASSIFICATION REPORT")
print(classification_report(
    y_test,
    predictions,
    digits=4,
    zero_division=0,
))

classes = pipeline.named_steps["classifier"].classes_
print("CONFUSION MATRIX")
print("Class order:", list(classes))
print(confusion_matrix(y_test, predictions, labels=classes))

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(pipeline, MODEL_PATH)

print("\nSaved model:", MODEL_PATH)

# Natural-language diagnostic examples.
examples = [
    (
        "drug_recall",
        "A pharmaceutical company withdrew several batches "
        "of blood pressure medicine after metal particles "
        "were discovered in the capsules."
    ),
    (
        "drug_shortage",
        "Hospitals are experiencing limited availability "
        "of an injectable antibiotic because production "
        "cannot meet current demand."
    ),
    (
        "drug_recall",
        "A manufacturer is removing contaminated tablets "
        "from pharmacies due to possible patient safety risks."
    ),
    (
        "drug_shortage",
        "A disruption at a manufacturing facility has "
        "reduced the supply of a critical medication, "
        "leaving healthcare providers unable to obtain "
        "normal quantities."
    ),
]

print("\nNATURAL-LANGUAGE DIAGNOSTIC TEST")
correct = 0

for expected, document in examples:
    cleaned = remove_field_labels(document)
    predicted = pipeline.predict([cleaned])[0]
    confidence = pipeline.predict_proba([cleaned])[0].max()

    is_correct = predicted == expected
    correct += int(is_correct)

    print(
        f"Expected: {expected:15s} | "
        f"Predicted: {predicted:15s} | "
        f"Confidence: {confidence:.2%} | "
        f"Correct: {is_correct}"
    )

print(f"\nDiagnostic accuracy: {correct}/{len(examples)}")
