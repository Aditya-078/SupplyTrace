
import json
import sqlite3
from pathlib import Path


DB_PATH = Path("data/processed/supplytrace.db")
OUTPUT_PATH = Path("data/processed/drug_dictionary.json")

drug_names = set()


def add_names(value):
    """Add valid drug names to the dictionary."""

    if isinstance(value, str):
        name = " ".join(value.split()).strip().lower()

        if len(name) >= 3:
            drug_names.add(name)

    elif isinstance(value, list):
        for item in value:
            add_names(item)


with sqlite3.connect(DB_PATH) as conn:
    rows = conn.execute("""
        SELECT metadata_json
        FROM documents
        WHERE source_type IN ('drug_recall', 'drug_shortage')
          AND duplicate_of IS NULL
          AND metadata_json IS NOT NULL
    """).fetchall()


for (metadata_json,) in rows:
    metadata = json.loads(metadata_json)

    record = metadata.get("original_record", {})
    openfda = record.get("openfda") or {}

    # Drug names from the original FDA record.
    add_names(record.get("generic_name"))

    # Drug names from OpenFDA metadata.
    add_names(openfda.get("generic_name"))
    add_names(openfda.get("brand_name"))
    add_names(openfda.get("substance_name"))


# Sort for reproducibility.
drug_names = sorted(drug_names)

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(
        drug_names,
        file,
        indent=2,
        ensure_ascii=False,
    )


print("PHARMACEUTICAL DICTIONARY")
print("=" * 50)
print("Records processed:", len(rows))
print("Unique name entries:", len(drug_names))

print("\nSample entries:")

for name in drug_names[:20]:
    print(" -", name)

print("\nSaved dictionary:", OUTPUT_PATH)
