import json
import re
import sqlite3
from pathlib import Path

PATH = Path("data/evaluation/benchmark_draft.json")

data = json.loads(PATH.read_text(encoding="utf-8"))

conn = sqlite3.connect("data/processed/supplytrace.db")
conn.row_factory = sqlite3.Row

recalls = []
shortages = []

def normalize(value):
    return " ".join(str(value or "").casefold().split())

for row in conn.execute("""
    SELECT document_id, source_type,
           published_at, metadata_json
    FROM documents
    WHERE duplicate_of IS NULL
      AND source_type IN ('drug_recall', 'drug_shortage')
"""):
    item = dict(row)
    item["record"] = json.loads(
        item["metadata_json"] or "{}"
    ).get("original_record", {})

    if item["source_type"] == "drug_recall":
        recalls.append(item)
    else:
        shortages.append(item)

corrections = []
errors = []

print("\n=== TEMPORAL REFERENCE CORRECTIONS ===")

for case in data["queries"]:

    if case["category"] != "temporal_search":
        continue

    expected = case["expected_answer"]

    pattern = (
        r"(?<!\w)"
        + re.escape(normalize(expected["drug"]))
        + r"(?!\w)"
    )

    matches = [
        d for d in recalls
        if d["published_at"]
        and expected["start_year"]
        <= int(d["published_at"][:4])
        <= expected["end_year"]
        and re.search(
            pattern,
            normalize(
                d["record"].get("product_description")
            )
        )
    ]

    old_ids = set(case["relevant_document_ids"])
    new_ids = {d["document_id"] for d in matches}

    if old_ids != new_ids:

        corrections.append({
            "query_id": case["id"],
            "drug": expected["drug"],
            "old_count": len(old_ids),
            "new_count": len(new_ids),
            "removed_ids": sorted(old_ids - new_ids),
            "added_ids": sorted(new_ids - old_ids),
            "reason": "Whole-word drug matching"
        })

    case["relevant_document_ids"] = sorted(new_ids)
    expected["matching_records"] = len(new_ids)

    print(
        f"{case['id']} | {expected['drug']} | "
        f"{len(old_ids)} -> {len(new_ids)}"
    )

print("\n=== REFERENCE COMPLETENESS CHECK ===")

for case in data["queries"]:

    expected = case["expected_answer"]
    category = case["category"]
    actual_ids = None

    if category in {
        "exact_lookup", "relationship_search"
    }:

        if "recall_number" in expected:
            actual_ids = {
                d["document_id"] for d in recalls
                if d["record"].get("recall_number")
                == expected["recall_number"]
            }

        elif "package_ndc" in expected:
            actual_ids = {
                d["document_id"] for d in shortages
                if d["record"].get("package_ndc")
                == expected["package_ndc"]
            }

    elif category == "multi_step":

        if "company" in expected:

            actual_ids = {
                d["document_id"] for d in recalls
                if normalize(
                    d["record"].get("recalling_firm")
                ) == normalize(expected["company"])
                and d["record"].get("recall_number")
            }

        elif "drug" in expected:

            target = normalize(expected["drug"])

            pattern = (
                r"(?<!\w)" + re.escape(target) + r"(?!\w)"
            )

            recall_ids = set()

            for d in recalls:

                record = d["record"]

                names = (record.get("openfda") or {}).get(
                    "generic_name", []
                )

                if isinstance(names, str):
                    names = [names]

                if (
                    target in {
                        normalize(n) for n in (names or [])
                    }
                    or re.search(
                        pattern,
                        normalize(
                            record.get("product_description")
                        )
                    )
                ):
                    recall_ids.add(d["document_id"])

            shortage_ids = {
                d["document_id"] for d in shortages
                if normalize(
                    d["record"].get("generic_name")
                ) == target
            }

            actual_ids = recall_ids | shortage_ids

            if len(recall_ids) != expected["recall_count"]:
                errors.append(
                    f"{case['id']}: Recall count mismatch"
                )

            if len(shortage_ids) != expected["shortage_count"]:
                errors.append(
                    f"{case['id']}: Shortage count mismatch"
                )

    elif category == "insufficient_evidence":

        identifier = re.search(
            r"D-\d+-\d{4}", case["query"]
        ).group()

        actual_ids = {
            d["document_id"] for d in recalls
            if d["record"].get("recall_number")
            == identifier
        }

    if actual_ids is not None:

        reference_ids = set(
            case["relevant_document_ids"]
        )

        passed = actual_ids == reference_ids

        if not passed:
            errors.append(
                f"{case['id']}: Reference set mismatch"
            )

        print(
            f"{case['id']} | "
            f"{'PASS' if passed else 'FAIL'} | "
            f"References: {len(reference_ids)} | "
            f"Database matches: {len(actual_ids)}"
        )

data.setdefault(
    "reference_corrections", []
).extend(corrections)

data["reference_matching_policy"] = {
    "temporal": "Whole-word product description matching "
                "with inclusive publication-year bounds",
    "shortage_ndc": "Exact top-level package NDC",
    "company": "Normalized exact recalling firm",
    "drug_recall": "Exact generic name or bounded "
                   "product description phrase",
    "drug_shortage": "Normalized exact generic name",
    "negative_cases": "Absence within the local corpus"
}

data["benchmark_status"] = "draft"

if not errors:
    PATH.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

print("\n=== FINAL REFERENCE AUDIT ===")
print("Queries:", len(data["queries"]))
print("Corrections:", len(corrections))
print("Errors:", len(errors))
print("Reference occurrences:", sum(
    len(q["relevant_document_ids"])
    for q in data["queries"]
))
print("Unique reference documents:", len({
    doc_id
    for q in data["queries"]
    for doc_id in q["relevant_document_ids"]
}))

for error in errors:
    print("ERROR:", error)

print("Completeness checks passed:", not errors)

conn.close()
