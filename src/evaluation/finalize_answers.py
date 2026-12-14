import json
import hashlib
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

ROOT = Path("data/evaluation")

RESULTS = ROOT / "independent_results.json"
BACKUP = ROOT / "independent_results_preliminary.json"
REVIEW = ROOT / "answer_quality_assessment.json"
BENCHMARK = ROOT / "benchmark.json"
MANIFEST = ROOT / "benchmark_manifest.json"
REVIEW_MD = ROOT / "answer_quality_review.md"
FINAL_MD = ROOT / "answer_quality_review_final.md"

data = json.loads(RESULTS.read_text(encoding="utf-8"))
manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

assert hashlib.sha256(
    BENCHMARK.read_bytes()
).hexdigest() == manifest["benchmark_sha256"]

assert data["benchmark_sha256"] == (
    manifest["benchmark_sha256"]
)

reviews = {
    "Q006": (
        "incorrect",
        "Relevant NDC record retrieved, but answer "
        "omits requested drug and shortage status."
    ),
    "Q007": (
        "incorrect",
        "General shortage passages instead of "
        "the requested Dexmedetomidine record."
    ),
    "Q008": (
        "incorrect",
        "General shortage passages instead of "
        "the requested Dextrose record."
    ),
    "Q009": (
        "incorrect",
        "General shortage passages instead of "
        "the requested Methylphenidate record."
    ),
    "Q010": (
        "incorrect",
        "General shortage passages instead of "
        "the requested Clonazepam record."
    ),
    "Q041": (
        "incorrect",
        "Relevant topic retrieved but the "
        "expected count of 330 is absent."
    ),
    "Q042": (
        "correct",
        "Explicitly states four new shortages "
        "in calendar year 2025."
    ),
    "Q043": (
        "incorrect",
        "Temporal routing returned no evidence; "
        "expected count of 167 absent."
    ),
    "Q044": (
        "incorrect",
        "Temporal routing returned no evidence; "
        "expected count of 1424 absent."
    ),
    "Q045": (
        "incorrect",
        "Temporal routing returned no evidence; "
        "expected count of 224 absent."
    ),
    "Q046": (
        "incorrect",
        "Returns submission count and statutory "
        "text, not the inspection count of 10. "
        "Footnote markers are not answer values."
    ),
    "Q047": (
        "incorrect",
        "Relevant discussion of FDA forms, "
        "but expected count of 2590 absent."
    ),
    "Q048": (
        "incorrect",
        "Temporal routing returned no evidence; "
        "expected frequency of 30 absent."
    ),
    "Q049": (
        "partial",
        "Explains prevention and mitigation, "
        "but omits explicit additional time, "
        "manufacturer collaboration and "
        "maintenance of treatment options."
    ),
    "Q050": (
        "correct",
        "Explains FDA-DEA coordination and "
        "possible manufacturer quota increase."
    )
}

rows = data["per_query"]

assert len(rows) == 60

assert {
    row["id"] for row in rows
    if row["answer_label"] == "review_required"
} == set(reviews)

print("Review method: AI-assisted content assessment")
print("15 proposed answer labels:")
print()

for query_id, (label, reason) in reviews.items():
    print(f"{query_id}: {label} | {reason}")

confirmation = input(
    "\nHave you reviewed and accepted these labels? "
    "Type YES to finalize: "
)

if confirmation.strip() != "YES":
    raise SystemExit("Assessment not finalized.")

if not BACKUP.exists():
    BACKUP.write_bytes(RESULTS.read_bytes())

for row in rows:

    query_id = row["id"]

    row["preliminary_answer_label"] = row["answer_label"]

    if query_id in reviews:

        label, reason = reviews[query_id]

        row["answer_label"] = label
        row["answer_review_reason"] = reason
        row["answer_scoring_method"] = (
            "ai_assisted_developer_confirmed_review"
        )

    else:

        row["answer_review_reason"] = (
            "Retained structured or abstention "
            "assessment after answer review."
        )

    row["answer_score"] = {
        "correct": 1.0,
        "partial": 0.5,
        "incorrect": 0.0
    }[row["answer_label"]]


def finalize_metrics(metrics, selected_rows):

    counts = Counter(
        row["answer_label"] for row in selected_rows
    )

    total = len(selected_rows)

    metrics["answer_labels"] = {
        label: counts[label]
        for label in [
            "correct", "partial", "incorrect"
        ]
    }

    metrics["answer_review_pending"] = 0

    metrics["strict_answer_accuracy"] = round(
        counts["correct"] / total, 6
    )

    metrics["partial_credit_answer_score"] = round(
        sum(
            row["answer_score"]
            for row in selected_rows
        ) / total, 6
    )

    metrics["correct_or_partial_rate"] = round(
        (
            counts["correct"] + counts["partial"]
        ) / total, 6
    )


finalize_metrics(data["overall"], rows)

for category, metrics in data["by_category"].items():

    selected = [
        row for row in rows
        if row["category"] == category
    ]

    finalize_metrics(metrics, selected)

counts = data["overall"]["answer_labels"]

assert counts == {
    "correct": 37,
    "partial": 11,
    "incorrect": 12
}

reviewed_at = datetime.now(timezone.utc).isoformat()

data["evaluation_status"] = "completed"

data["answer_review"] = {
    "method": (
        "Structured comparisons and AI-assisted "
        "content review with developer confirmation"
    ),
    "reviewed_at": reviewed_at,
    "developer_confirmed": True,
    "independent_human_annotation": False,
    "content_reviewed_queries": 15,
    "structured_assessment_queries": 45,
    "rubric": {
        "correct": 1.0,
        "partial": 0.5,
        "incorrect": 0.0
    }
}

data["limitations"] = [
    item for item in data["limitations"]
    if item not in {
        "Structured answer labels are provisional.",
        "Semantic and NDC answers require content review."
    }
]

data["limitations"].extend([
    "Answer review was AI-assisted and developer-confirmed, "
    "not independently annotated by multiple humans.",
    "Multi-step correctness includes structured "
    "investigation results and evidence.",
    "Temporal correctness includes corpus completeness.",
    "Semantic questions primarily reference one FDA report.",
    "Partial-credit scores depend on the assessment rubric.",
    "No backend changes were made during answer assessment."
])

assessment = {
    "benchmark_sha256": manifest["benchmark_sha256"],
    "reviewed_at": reviewed_at,
    "review_method": data["answer_review"],
    "assessments": [
        {
            "id": row["id"],
            "label": row["answer_label"],
            "score": row["answer_score"],
            "reason": row["answer_review_reason"],
            "method": row["answer_scoring_method"]
        }
        for row in rows
    ]
}

REVIEW.write_text(
    json.dumps(assessment, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

review_text = REVIEW_MD.read_text(encoding="utf-8")

placeholder = "Final review label: __________"

assert review_text.count(placeholder) == 60

for row in rows:

    replacement = (
        f"Final review label: {row['answer_label']}\n\n"
        f"Assessment rationale: "
        f"{row['answer_review_reason']}"
    )

    review_text = review_text.replace(
        placeholder, replacement, 1
    )

FINAL_MD.write_text(review_text, encoding="utf-8")

RESULTS.write_text(
    json.dumps(data, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n=== FINAL ANSWER QUALITY ===")

print("Queries:", len(rows))
print("Correct:", counts["correct"])
print("Partial:", counts["partial"])
print("Incorrect:", counts["incorrect"])

print(
    "Strict accuracy:",
    f"{data['overall']['strict_answer_accuracy']:.2%}"
)

print(
    "Partial-credit score:",
    f"{data['overall']['partial_credit_answer_score']:.2%}"
)

print(
    "Correct or partial:",
    f"{data['overall']['correct_or_partial_rate']:.2%}"
)

print("\n=== CATEGORY ANSWER QUALITY ===")

for category, metrics in data["by_category"].items():

    print(
        category,
        "| Strict:",
        f"{metrics['strict_answer_accuracy']:.2%}",
        "| Partial credit:",
        f"{metrics['partial_credit_answer_score']:.2%}"
    )

print("\n=== SAVED FILES ===")
print(RESULTS)
print(BACKUP)
print(REVIEW)
print(FINAL_MD)

print("\nBenchmark unchanged.")
print("Answer-quality assessment completed.")
