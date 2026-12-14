import json
import sqlite3
import re
from pathlib import Path
from collections import Counter

PATH = Path("data/evaluation/benchmark_draft.json")

data = json.loads(PATH.read_text(encoding="utf-8"))
queries = data["queries"][:54]

assert len(queries) == 54

conn = sqlite3.connect("data/processed/supplytrace.db")
conn.row_factory = sqlite3.Row


def normalize(value):
    return " ".join(str(value or "").casefold().split())


recalls = []
shortages = []

for row in conn.execute("""
    SELECT document_id, source_type, metadata_json
    FROM documents
    WHERE duplicate_of IS NULL
      AND source_type IN (
          'drug_recall', 'drug_shortage'
      )
"""):
    item = dict(row)

    item["record"] = json.loads(
        item["metadata_json"] or "{}"
    ).get("original_record", {})

    if item["source_type"] == "drug_recall":
        recalls.append(item)
    else:
        shortages.append(item)


drugs = [
    "Etomidate Injection",
    "Sodium Acetate Injection",
    "Ropivacaine Hydrochloride Injection",
    "Warfarin Sodium Tablet",
    "Bumetanide Injection",
    "Everolimus Tablet"
]

for drug in drugs:

    target = normalize(drug)

    pattern = (
        r"(?<!\w)" + re.escape(target) + r"(?!\w)"
    )

    recall_matches = []

    for d in recalls:

        record = d["record"]

        names = (record.get("openfda") or {}).get(
            "generic_name", []
        )

        if isinstance(names, str):
            names = [names]

        description = normalize(
            record.get("product_description")
        )

        if (
            target in {
                normalize(name)
                for name in (names or [])
            }
            or re.search(pattern, description)
        ):
            recall_matches.append(d)

    shortage_matches = [
        d for d in shortages
        if normalize(
            d["record"].get("generic_name")
        ) == target
    ]

    recall_ids = sorted({
        d["document_id"] for d in recall_matches
    })

    shortage_ids = sorted({
        d["document_id"] for d in shortage_matches
    })

    expected_status = (
        "completed"
        if recall_ids and shortage_ids
        else "partial"
        if recall_ids or shortage_ids
        else "insufficient_evidence"
    )

    queries.append({
        "id": f"Q{len(queries) + 1:03d}",
        "category": "multi_step",
        "query": f"Find recalls and shortages for {drug}",
        "expected_answer": {
            "drug": drug,
            "recall_count": len(recall_ids),
            "shortage_count": len(shortage_ids),
            "recall_document_ids": recall_ids,
            "shortage_document_ids": shortage_ids,
            "expected_status": expected_status
        },
        "relevant_document_ids": sorted(
            set(recall_ids + shortage_ids)
        ),
        "review_required": True
    })

assert len(queries) == 60
assert len({q["query"] for q in queries}) == 60
assert len({q["id"] for q in queries}) == 60

data["queries"] = queries
data["benchmark_status"] = "draft"

PATH.write_text(
    json.dumps(data, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n=== FINAL SIX QUERIES ===")

for case in queries[54:]:
    expected = case["expected_answer"]

    print(
        f"{case['id']} | "
        f"{expected['drug']} | "
        f"Recalls: {expected['recall_count']} | "
        f"Shortages: {expected['shortage_count']} | "
        f"Status: {expected['expected_status']}"
    )

print("\n=== FINAL DISTRIBUTION ===")

for category, count in Counter(
    q["category"] for q in queries
).items():
    print(f"{category}: {count}")

print(f"\nTotal distinct queries: {len(queries)}")
print("Benchmark status: DRAFT")
print("Ground-truth review still required.")

conn.close()
