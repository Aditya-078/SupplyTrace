
import json
import sqlite3

import joblib
from sklearn.metrics import classification_report, confusion_matrix

DB_PATH = "data/processed/supplytrace.db"
MODEL_PATH = "models/document_classifier_baseline.joblib"

model = joblib.load(MODEL_PATH)

with sqlite3.connect(DB_PATH) as conn:
    rows = conn.execute("""
        SELECT source_type, metadata_json
        FROM documents
        WHERE source_type IN ('drug_recall', 'drug_shortage')
          AND duplicate_of IS NULL
          AND metadata_json IS NOT NULL
    """).fetchall()


def extract_content(source_type, metadata):
    """Extract descriptive content from the original FDA record."""

    record = metadata.get("original_record", {})

    if source_type == "drug_recall":
        fields = [
            "product_description",
            "reason_for_recall",
        ]
    else:
        fields = [
            "generic_name",
            "presentation",
            "resolved_note",
            "shortage_reason",
        ]

    parts = []

    for field in fields:
        value = record.get(field)

        if isinstance(value, str) and value.strip():
            parts.append(value.strip())

    return " ".join(parts)


    parts = []
    for field in fields:
        value = metadata.get(field)
        if isinstance(value, str) and value.strip():
            parts.append(value.strip())

    return " ".join(parts)


texts = []
labels = []

for source_type, metadata_json in rows:
    metadata = json.loads(metadata_json)
    content = extract_content(source_type, metadata)

    if content.strip():
        texts.append(content)
        labels.append(source_type)

print("Content-only documents:", len(texts))
print("Sample:", texts[0][:300] if texts else "NONE")

if not texts:
    print(
        "\nNo usable content found in metadata_json. "
        "We need to inspect the stored metadata structure."
    )
else:
    predictions = model.predict(texts)

    print("\nCONTENT-ONLY CLASSIFICATION REPORT")
    print(classification_report(
        labels, predictions, digits=4, zero_division=0
    ))

    print("CONFUSION MATRIX")
    print("Class order:", list(model.classes_))
    print(confusion_matrix(
        labels, predictions, labels=model.classes_
    ))
