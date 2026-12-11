
import json
import sqlite3
from pathlib import Path


DB_PATH = Path("data/processed/supplytrace.db")
OUTPUT_PATH = Path("data/processed/company_dictionary.json")

company_names = set()


def add_names(value):

    if isinstance(value, str):
        name = " ".join(value.casefold().split())

        if len(name) >= 3:
            company_names.add(name)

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

    add_names(record.get("recalling_firm"))
    add_names(record.get("company_name"))
    add_names(openfda.get("manufacturer_name"))


company_names = sorted(company_names)

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

    json.dump(
        company_names,
        file,
        indent=2,
        ensure_ascii=False,
    )


print("PHARMACEUTICAL COMPANY DICTIONARY")
print("=" * 50)
print("Records processed:", len(rows))
print("Unique company names:", len(company_names))

print("\nSample entries:")

for name in company_names[:20]:
    print(" -", name)

print("\nSaved dictionary:", OUTPUT_PATH)
