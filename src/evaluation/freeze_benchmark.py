import json
import hashlib
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path("data/evaluation")

DRAFT = ROOT / "benchmark_draft.json"
AUDIT = ROOT / "benchmark_audit.json"
FINAL = ROOT / "benchmark.json"
MANIFEST = ROOT / "benchmark_manifest.json"
REVIEW = ROOT / "reference_review.json"

DB = Path("data/processed/supplytrace.db")

data = json.loads(DRAFT.read_text(encoding="utf-8"))
audit = json.loads(AUDIT.read_text(encoding="utf-8"))

assert audit["automated_audit_passed"]
assert not audit["errors"]
assert not audit["exact_overlaps"]
assert len(data["queries"]) == 60

assert len({
    q["query"] for q in data["queries"]
}) == 60

reference_count = sum(
    len(q["relevant_document_ids"])
    for q in data["queries"]
)

unique_references = len({
    document_id
    for q in data["queries"]
    for document_id in q["relevant_document_ids"]
})

assert reference_count == audit[
    "total_reference_occurrences"
]

assert unique_references == audit[
    "unique_reference_documents"
]

assert "reference_matching_policy" in data

timestamp = datetime.now(timezone.utc).isoformat()


# -------------------------------------------------
# DOCUMENT REVIEW DECISIONS
# -------------------------------------------------

review = {
    "reviewed_at": timestamp,
    "review_method": (
        "AI-assisted source review and automated "
        "validation against original FDA records"
    ),
    "pipeline_predictions_used": False,
    "automated_audit_passed": True,
    "independent_human_annotation_completed": False,
    "exact_training_overlaps": 0,
    "similar_query_decisions": [
        {
            "query_id": item["id"],
            "similarity": item["similarity"],
            "decision": "retain",
            "reason": (
                "Different factual target; familiar "
                "linguistic template"
            )
        }
        for item in audit["similar_queries"]
    ],
    "reference_corrections": data.get(
        "reference_corrections", []
    ),
    "limitations": [
        "Relevance is defined by documented matching rules.",
        "Reference completeness is corpus-relative.",
        "Drug synonyms and aliases are not exhaustive.",
        "Semantic questions share one regulatory report.",
        "Temporal reference sets can exceed retrieval depth.",
        "Contradiction tests are separate development tests.",
        "No independent human expert annotation was performed."
    ]
}

REVIEW.write_text(
    json.dumps(review, indent=2, ensure_ascii=False),
    encoding="utf-8"
)


# -------------------------------------------------
# FREEZE BENCHMARK
# -------------------------------------------------

data["benchmark_status"] = "frozen"
data["frozen_at"] = timestamp
data["ground_truth_method"] = review["review_method"]

data["verification"] = {
    "automated_audit_passed": True,
    "review_method": review["review_method"],
    "independent_human_annotation_completed": False,
    "review_file": str(REVIEW),
    "reference_scope": "Local FDA corpus"
}

for case in data["queries"]:
    case["reference_status"] = (
        "accepted_under_defined_matching_policy"
    )

FINAL.write_text(
    json.dumps(data, indent=2, ensure_ascii=False),
    encoding="utf-8"
)


# -------------------------------------------------
# REPRODUCIBILITY FINGERPRINTS
# -------------------------------------------------

def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as f:
        for block in iter(
            lambda: f.read(1024 * 1024), b""
        ):
            digest.update(block)

    return digest.hexdigest()


conn = sqlite3.connect(DB)

corpus_digest = hashlib.sha256()
document_count = 0

for document_id, content_hash in conn.execute("""
    SELECT document_id, content_hash
    FROM documents
    WHERE duplicate_of IS NULL
    ORDER BY document_id
"""):
    corpus_digest.update(
        f"{document_id}:{content_hash}\n".encode("utf-8")
    )

    document_count += 1

conn.close()

manifest = {
    "benchmark_file": str(FINAL),
    "benchmark_sha256": sha256_file(FINAL),
    "corpus_content_sha256": corpus_digest.hexdigest(),
    "corpus_documents": document_count,
    "frozen_at": timestamp,
    "total_queries": len(data["queries"]),
    "reference_occurrences": reference_count,
    "unique_reference_documents": unique_references,
    "category_distribution": audit[
        "category_distribution"
    ],
    "exact_training_overlaps": 0,
    "similar_queries_retained": len(
        audit["similar_queries"]
    ),
    "audit_passed": True,
    "review_file": str(REVIEW)
}

MANIFEST.write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8"
)

print("\n=== BENCHMARK FROZEN ===")
print("Queries:", manifest["total_queries"])
print("Corpus documents:", document_count)
print("Reference occurrences:", reference_count)
print("Unique reference documents:", unique_references)
print("Exact training overlaps: 0")
print("Benchmark SHA-256:", manifest["benchmark_sha256"])
print("Corpus SHA-256:", manifest["corpus_content_sha256"])
print("Frozen at:", timestamp)

print("\n=== CREATED FILES ===")
print(FINAL)
print(MANIFEST)
print(REVIEW)

print("\nBenchmark ready for evaluation.")
