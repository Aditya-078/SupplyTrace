import csv
import json
import sqlite3
import re
from pathlib import Path
from collections import Counter
from difflib import SequenceMatcher

BENCHMARK = Path("data/evaluation/benchmark_draft.json")
INTENT = Path("data/intent/queries.csv")
OUTPUT = Path("data/evaluation/benchmark_audit.json")
REVIEW = Path("data/evaluation/ground_truth_review.md")

data = json.loads(BENCHMARK.read_text(encoding="utf-8"))
queries = data["queries"]

conn = sqlite3.connect("data/processed/supplytrace.db")
conn.row_factory = sqlite3.Row


def normalize(value):
    return " ".join(
        re.findall(r"\w+", str(value).casefold())
    )


errors = []
warnings = []
overlaps = []
similar_queries = []
review_lines = [
    "# Independent Benchmark Ground-Truth Review",
    "",
    "Review reference answers against original evidence.",
    "Do not inspect system predictions during this review.",
    ""
]

assert len(queries) == 60

normalized_queries = [
    normalize(q["query"]) for q in queries
]

if len(set(normalized_queries)) != len(queries):
    errors.append("Duplicate benchmark queries detected.")

if len({q["id"] for q in queries}) != len(queries):
    errors.append("Duplicate benchmark IDs detected.")


# -------------------------------------------------
# TRAINING, VALIDATION AND TEST OVERLAP
# -------------------------------------------------

if not INTENT.exists():
    errors.append("Intent dataset not found.")
    intent_queries = []
else:
    with INTENT.open(
        encoding="utf-8-sig", newline=""
    ) as f:
        intent_queries = list(csv.DictReader(f))

for case in queries:

    query = normalize(case["query"])

    for item in intent_queries:

        previous = normalize(item["query"])

        if query == previous:
            overlaps.append({
                "id": case["id"],
                "query": case["query"],
                "matched_query": item["query"],
                "split": item.get("split")
            })

    if intent_queries:

        best = max(
            intent_queries,
            key=lambda item: SequenceMatcher(
                None, query,
                normalize(item["query"])
            ).ratio()
        )

        similarity = SequenceMatcher(
            None, query,
            normalize(best["query"])
        ).ratio()

        if 0.85 <= similarity < 1.0:
            similar_queries.append({
                "id": case["id"],
                "query": case["query"],
                "similar_query": best["query"],
                "split": best.get("split"),
                "similarity": round(similarity, 4)
            })


# -------------------------------------------------
# REFERENCE DOCUMENT INTEGRITY
# -------------------------------------------------

checked_documents = set()
total_references = 0

for case in queries:

    case_id = case["id"]
    category = case["category"]
    expected = case["expected_answer"]
    ids = case["relevant_document_ids"]

    total_references += len(ids)

    review_lines.extend([
        f"## {case_id}: {case['query']}",
        "",
        f"Category: {category}",
        "",
        "### Expected answer",
        "",
        "```json",
        json.dumps(
            expected, indent=2, ensure_ascii=False
        ),
        "```",
        "",
        f"Relevant documents: {len(ids)}",
        ""
    ])

    negative = category in {
        "unsupported",
        "insufficient_evidence"
    }

    if negative and ids:
        errors.append(
            f"{case_id}: Negative case has reference documents."
        )

    if not negative and not ids:
        errors.append(
            f"{case_id}: Missing reference documents."
        )

    if category == "insufficient_evidence":

        identifier = re.search(
            r"D-\d+-\d{4}", case["query"]
        )

        if identifier:
            count = conn.execute("""
                SELECT COUNT(*)
                FROM documents
                WHERE source_type = 'drug_recall'
                  AND duplicate_of IS NULL
                  AND json_extract(
                      metadata_json,
                      '$.original_record.recall_number'
                  ) = ?
            """, (identifier.group(),)).fetchone()[0]

            if count:
                errors.append(
                    f"{case_id}: Missing recall actually exists."
                )

    for document_id in ids:

        row = conn.execute("""
            SELECT document_id, title, source_type,
                   source_url, published_at,
                   duplicate_of, metadata_json, text
            FROM documents
            WHERE document_id = ?
        """, (document_id,)).fetchone()

        if row is None:
            errors.append(
                f"{case_id}: Missing document {document_id}"
            )
            continue

        checked_documents.add(document_id)

        if row["duplicate_of"] is not None:
            errors.append(
                f"{case_id}: Duplicate document {document_id}"
            )

        record = json.loads(
            row["metadata_json"] or "{}"
        ).get("original_record", {})

        review_lines.extend([
            f"### Source: {document_id}",
            "",
            f"Title: {row['title']}",
            f"Source type: {row['source_type']}",
            f"Publication date: {row['published_at']}",
            f"URL: {row['source_url']}",
            ""
        ])

        if category == "relationship_search":

            field = expected["field"]

            if record.get(field) != expected["value"]:
                errors.append(
                    f"{case_id}: Relationship value mismatch."
                )

            if (
                record.get("recall_number")
                != expected["recall_number"]
            ):
                errors.append(
                    f"{case_id}: Recall identifier mismatch."
                )

        if category == "temporal_search":

            date = row["published_at"]

            if not date:
                errors.append(
                    f"{case_id}: Missing publication date."
                )
            elif not (
                expected["start_year"]
                <= int(date[:4])
                <= expected["end_year"]
            ):
                errors.append(
                    f"{case_id}: Date outside expected range."
                )

            description = str(
                record.get("product_description", "")
            )

            if (
                expected["drug"].casefold()
                not in description.casefold()
            ):
                errors.append(
                    f"{case_id}: Drug description mismatch."
                )

        if category == "exact_lookup":

            if "recall_number" in expected:

                for field in [
                    "recall_number",
                    "recalling_firm",
                    "classification"
                ]:
                    if record.get(field) != expected.get(field):
                        errors.append(
                            f"{case_id}: {field} mismatch."
                        )

            elif "package_ndc" in expected:

                if (
                    record.get("package_ndc")
                    != expected["package_ndc"]
                ):
                    errors.append(
                        f"{case_id}: NDC mismatch."
                    )

        if record:
            review_lines.extend([
                "```json",
                json.dumps(
                    record, indent=2,
                    ensure_ascii=False
                ),
                "```",
                ""
            ])

        else:
            review_lines.extend([
                "### Original document text",
                "",
                row["text"] or "",
                ""
            ])

    review_lines.extend([
        "- [ ] Reference answer reviewed",
        "- [ ] Source relevance reviewed",
        "- [ ] Missing evidence considered",
        "",
        "---",
        ""
    ])


# -------------------------------------------------
# SAVE AUDIT
# -------------------------------------------------

if overlaps:
    errors.append(
        f"{len(overlaps)} exact intent dataset overlaps."
    )

if similar_queries:
    warnings.append(
        f"{len(similar_queries)} similar query pairs "
        "require review."
    )

audit = {
    "total_queries": len(queries),
    "distinct_queries": len(set(normalized_queries)),
    "category_distribution": dict(Counter(
        q["category"] for q in queries
    )),
    "intent_queries_checked": len(intent_queries),
    "exact_overlaps": overlaps,
    "similar_queries": similar_queries,
    "total_reference_occurrences": total_references,
    "unique_reference_documents": len(checked_documents),
    "errors": errors,
    "warnings": warnings,
    "automated_audit_passed": not errors,
    "manual_review_completed": False,
    "benchmark_frozen": False
}

OUTPUT.write_text(
    json.dumps(audit, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

REVIEW.write_text(
    "\n".join(review_lines),
    encoding="utf-8"
)

print("\n=== BENCHMARK AUDIT ===")
print("Total queries:", audit["total_queries"])
print("Distinct queries:", audit["distinct_queries"])
print("Intent queries checked:", len(intent_queries))
print("Exact overlaps:", len(overlaps))
print("Similar query pairs:", len(similar_queries))
print("Reference occurrences:", total_references)
print("Unique reference documents:", len(checked_documents))
print("Errors:", len(errors))
print("Warnings:", len(warnings))

for error in errors:
    print("ERROR:", error)

for warning in warnings:
    print("WARNING:", warning)

print("\n=== EXACT OVERLAPS ===")
for item in overlaps:
    print(item)

print("\n=== SIMILAR QUERIES ===")
for item in similar_queries:
    print(item)

print("\nAutomated audit passed:", not errors)
print("Manual review completed: False")
print("Benchmark frozen: False")
print("Audit file:", OUTPUT)
print("Review file:", REVIEW)

conn.close()
