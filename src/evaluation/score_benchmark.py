import json
import hashlib
import statistics
import math
from pathlib import Path
from collections import Counter

ROOT = Path("data/evaluation")

BENCHMARK = ROOT / "benchmark.json"
PREDICTIONS = ROOT / "benchmark_predictions.json"
MANIFEST = ROOT / "benchmark_manifest.json"
OUTPUT = ROOT / "independent_results.json"
REVIEW = ROOT / "answer_quality_review.md"

benchmark = json.loads(
    BENCHMARK.read_text(encoding="utf-8")
)

predictions = json.loads(
    PREDICTIONS.read_text(encoding="utf-8")
)

manifest = json.loads(
    MANIFEST.read_text(encoding="utf-8")
)

assert hashlib.sha256(
    BENCHMARK.read_bytes()
).hexdigest() == manifest["benchmark_sha256"]

assert predictions["benchmark_sha256"] == (
    manifest["benchmark_sha256"]
)

assert predictions["corpus_content_sha256"] == (
    manifest["corpus_content_sha256"]
)

cases = benchmark["queries"]

prediction_map = {
    p["id"]: p for p in predictions["predictions"]
}

assert len(cases) == len(prediction_map) == 60
assert set(prediction_map) == {
    c["id"] for c in cases
}

EXPECTED_ROUTES = {
    "exact_lookup": {"bm25"},
    "relationship_search": {"relationship"},
    "temporal_search": {"temporal"},
    "insufficient_evidence": {"bm25"},
    "unsupported": {"unsupported"},
    "semantic_search": {"hybrid", "semantic"},
    "multi_step": {"multi_step"}
}


def normalize(value):
    return " ".join(
        str(value or "").casefold().split()
    )


def mean(values):
    values = [
        v for v in values if v is not None
    ]

    return round(
        statistics.mean(values), 6
    ) if values else None


def unique_ids(items):
    return list(dict.fromkeys(
        item["document_id"]
        for item in items
        if item.get("document_id")
    ))


def percentile(values, p):
    values = sorted(values)

    if not values:
        return None

    position = (len(values) - 1) * p

    lower = math.floor(position)
    upper = math.ceil(position)

    return round(
        values[lower]
        + (values[upper] - values[lower])
        * (position - lower),
        4
    )


def evidence_metrics(returned, relevant):
    returned = set(returned)
    relevant = set(relevant)

    if not relevant:
        return {
            "precision": None,
            "recall": None,
            "f1": None
        }

    tp = len(returned & relevant)

    precision = (
        tp / len(returned) if returned else 0
    )

    recall = tp / len(relevant)

    f1 = (
        2 * precision * recall
        / (precision + recall)
        if precision + recall else 0
    )

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1
    }


rows = []

review = [
    "# Frozen Benchmark Answer Quality Review",
    "",
    "Assess the actual returned answer, not merely",
    "the presence of a relevant source.",
    "",
    "Labels: correct, partial, incorrect.",
    "For temporal queries, assess returned-record",
    "validity separately from corpus completeness.",
    ""
]

print("\n=== PER-QUERY EVALUATION ===")

for case in cases:

    query_id = case["id"]
    category = case["category"]
    expected = case["expected_answer"]

    prediction = prediction_map[query_id]

    assert prediction["query"] == case["query"]

    result = prediction.get("result") or {}

    route = result.get("route", "error")
    status = result.get("status", "error")

    relevant = set(
        case["relevant_document_ids"]
    )

    returned = unique_ids(
        result.get("sources") or []
    )

    returned_set = set(returned)

    metrics = evidence_metrics(
        returned, relevant
    )

    route_correct = (
        route in EXPECTED_ROUTES[category]
    )

    # Final source ordering, not raw retriever ranking.
    # Multi-step investigations are excluded.
    ranked = (
        bool(relevant)
        and category != "multi_step"
    )

    precision_at_5 = None
    recall_at_5 = None
    hit_at_5 = None
    mrr_at_5 = None

    if ranked:

        first_five = returned[:5]

        hits = len(
            set(first_five) & relevant
        )

        precision_at_5 = hits / 5
        recall_at_5 = hits / len(relevant)
        hit_at_5 = int(hits > 0)

        mrr_at_5 = next(
            (
                1 / rank
                for rank, doc_id in enumerate(
                    first_five, start=1
                )
                if doc_id in relevant
            ),
            0.0
        )

    abstention_correct = None
    safe_abstention = None

    if category in {
        "unsupported",
        "insufficient_evidence"
    }:

        expected_status = (
            "unsupported"
            if category == "unsupported"
            else "insufficient_evidence"
        )

        abstention_correct = (
            status == expected_status
            and not returned
        )

        safe_abstention = (
            status in {
                "unsupported",
                "insufficient_evidence"
            }
            and not result.get("supported_facts")
            and not result.get("extracted_passages")
        )

    # ---------------------------------------------
    # STRUCTURED ANSWER CHECKS
    # ---------------------------------------------

    answer = str(result.get("answer") or "")
    answer_normalized = normalize(answer)

    answer_label = "review_required"
    scoring_method = "manual_answer_review"

    if not prediction["execution_success"]:

        answer_label = "incorrect"
        scoring_method = "execution_failure"

    elif category == "relationship_search":

        matched = any(
            fact.get("status") == "supported"
            and fact.get("document_id") in relevant
            and fact.get("field") == expected["field"]
            and normalize(
                fact.get("claimed_value")
            ) == normalize(expected["value"])
            and normalize(
                expected["recall_number"]
            ) in normalize(fact.get("claim"))
            for fact in (
                result.get("supported_facts") or []
            )
        )

        answer_label = (
            "correct" if matched else "incorrect"
        )

        scoring_method = "structured_claim_comparison"

    elif (
        category == "exact_lookup"
        and "recall_number" in expected
    ):

        matched = (
            returned_set == relevant
            and all(
                normalize(expected[field])
                in answer_normalized
                for field in [
                    "recall_number",
                    "recalling_firm",
                    "classification"
                ]
            )
        )

        answer_label = (
            "correct" if matched else "incorrect"
        )

        scoring_method = "reference_field_comparison"

    elif category in {
        "unsupported",
        "insufficient_evidence"
    }:

        answer_label = (
            "correct" if abstention_correct
            else "partial" if safe_abstention
            else "incorrect"
        )

        scoring_method = "abstention_policy"

    elif category == "temporal_search":

        if returned_set == relevant:
            answer_label = "correct"

        elif returned_set & relevant:
            answer_label = "partial"

        else:
            answer_label = "incorrect"

        scoring_method = "temporal_evidence_completeness"

    elif category == "multi_step":

        investigation = (
            result.get("investigation") or {}
        )

        steps = investigation.get("steps") or []

        step_map = {
            step["task"]: step for step in steps
        }

        verification = (
            result.get("association_verification")
            or {}
        )

        verification_ok = (
            verification.get("checked", 0) > 0
            and verification.get("unverified") == 0
            and verification.get("checked")
            == verification.get("supported")
        )

        step_correct = False

        if "company" in expected:

            anchor = step_map.get(
                "retrieve_recall_relationships", {}
            )

            downstream = step_map.get(
                "retrieve_other_company_recalls", {}
            )

            recall_numbers = {
                normalize(item.get("recall_id"))
                for item in downstream.get(
                    "evidence", []
                )
            }

            expected_numbers = {
                normalize(number)
                for number in expected[
                    "other_recall_numbers"
                ]
            }

            step_correct = (
                normalize(anchor.get("input"))
                == normalize(expected["anchor_recall"])
                and normalize(downstream.get("input"))
                == normalize(expected["company"])
                and recall_numbers == expected_numbers
                and len(unique_ids(
                    downstream.get("evidence", [])
                )) == expected["other_recall_count"]
                and 1 in downstream.get("depends_on", [])
                and status == "completed"
            )

        elif "drug" in expected:

            recall_step = step_map.get(
                "retrieve_drug_recalls", {}
            )

            shortage_step = step_map.get(
                "retrieve_drug_shortages", {}
            )

            recall_ids = set(unique_ids(
                recall_step.get("evidence", [])
            ))

            shortage_ids = set(unique_ids(
                shortage_step.get("evidence", [])
            ))

            step_correct = (
                normalize(recall_step.get("input"))
                == normalize(expected["drug"])
                and normalize(shortage_step.get("input"))
                == normalize(expected["drug"])
                and recall_ids == set(
                    expected["recall_document_ids"]
                )
                and shortage_ids == set(
                    expected["shortage_document_ids"]
                )
                and len(recall_ids)
                == expected["recall_count"]
                and len(shortage_ids)
                == expected["shortage_count"]
                and status == expected["expected_status"]
            )

        complete = (
            returned_set == relevant
            and step_correct
            and verification_ok
        )

        answer_label = (
            "correct" if complete
            else "partial" if returned_set & relevant
            else "incorrect"
        )

        scoring_method = (
            "multi_step_reference_and_verification"
        )

    # ---------------------------------------------
    # SAVE PER-QUERY METRICS
    # ---------------------------------------------

    row = {
        "id": query_id,
        "category": category,
        "query": case["query"],
        "route": route,
        "status": status,
        "route_correct": route_correct,
        "execution_success": prediction[
            "execution_success"
        ],
        "reference_count": len(relevant),
        "returned_count": len(returned),
        "true_positives": len(
            returned_set & relevant
        ),
        "false_positives": len(
            returned_set - relevant
        ),
        "false_negatives": len(
            relevant - returned_set
        ),
        "evidence_precision": metrics["precision"],
        "evidence_recall": metrics["recall"],
        "evidence_f1": metrics["f1"],
        "exact_evidence_set_match": (
            returned_set == relevant
        ),
        "precision_at_5": precision_at_5,
        "recall_at_5": recall_at_5,
        "hit_at_5": hit_at_5,
        "mrr_at_5": mrr_at_5,
        "abstention_correct": abstention_correct,
        "safe_abstention": safe_abstention,
        "answer_label": answer_label,
        "answer_scoring_method": scoring_method,
        "latency_ms": prediction["wall_latency_ms"],
        "false_positive_ids": sorted(
            returned_set - relevant
        ),
        "missing_reference_ids": sorted(
            relevant - returned_set
        )
    }

    rows.append(row)

    print(
        f"{query_id} | {category} | "
        f"TP={row['true_positives']} | "
        f"FP={row['false_positives']} | "
        f"FN={row['false_negatives']} | "
        f"Answer={answer_label}"
    )

    review.extend([
        f"## {query_id}: {case['query']}",
        "",
        f"Category: {category}",
        f"Route: {route}",
        f"Status: {status}",
        f"Preliminary label: {answer_label}",
        f"Scoring method: {scoring_method}",
        "",
        "### Expected answer",
        "",
        "```json",
        json.dumps(
            expected, indent=2, ensure_ascii=False
        ),
        "```",
        "",
        "### Actual answer",
        "",
        answer,
        "",
        "### Evidence comparison",
        "",
        f"True positives: {row['true_positives']}",
        f"False positives: {row['false_positives']}",
        f"False negatives: {row['false_negatives']}",
        "",
        "Final review label: __________",
        "",
        "---",
        ""
    ])


# -------------------------------------------------
# AGGREGATE METRICS
# -------------------------------------------------

def summarize(items):

    labels = Counter(
        row["answer_label"] for row in items
    )

    positive = [
        row for row in items
        if row["reference_count"] > 0
    ]

    latencies = [
        row["latency_ms"] for row in items
    ]

    tp = sum(
        row["true_positives"] for row in positive
    )

    fp = sum(
        row["false_positives"] for row in positive
    )

    fn = sum(
        row["false_negatives"] for row in positive
    )

    micro_p = (
        tp / (tp + fp) if tp + fp else 0
    ) if positive else None

    micro_r = (
        tp / (tp + fn) if tp + fn else 0
    ) if positive else None

    micro_f1 = (
        2 * micro_p * micro_r
        / (micro_p + micro_r)
        if micro_p + micro_r else 0
    ) if positive else None

    return {
        "queries": len(items),
        "execution_success_rate": mean([
            int(r["execution_success"])
            for r in items
        ]),
        "routing_accuracy": mean([
            int(r["route_correct"])
            for r in items
        ]),
        "positive_evidence_queries": len(positive),
        "macro_evidence_precision": mean([
            r["evidence_precision"] for r in items
        ]),
        "macro_evidence_recall": mean([
            r["evidence_recall"] for r in items
        ]),
        "macro_evidence_f1": mean([
            r["evidence_f1"] for r in items
        ]),
        "micro_evidence_precision": micro_p,
        "micro_evidence_recall": micro_r,
        "micro_evidence_f1": micro_f1,
        "exact_evidence_set_accuracy": mean([
            int(r["exact_evidence_set_match"])
            for r in positive
        ]),
        "ranked_query_count": sum(
            r["hit_at_5"] is not None
            for r in items
        ),
        "precision_at_5": mean([
            r["precision_at_5"] for r in items
        ]),
        "recall_at_5": mean([
            r["recall_at_5"] for r in items
        ]),
        "hit_at_5": mean([
            r["hit_at_5"] for r in items
        ]),
        "mrr_at_5": mean([
            r["mrr_at_5"] for r in items
        ]),
        "strict_abstention_accuracy": mean([
            int(r["abstention_correct"])
            for r in items
            if r["abstention_correct"] is not None
        ]),
        "safe_abstention_rate": mean([
            int(r["safe_abstention"])
            for r in items
            if r["safe_abstention"] is not None
        ]),
        "mean_latency_ms": mean(latencies),
        "median_latency_ms": round(
            statistics.median(latencies), 4
        ),
        "p95_latency_ms": percentile(
            latencies, 0.95
        ),
        "max_latency_ms": max(latencies),
        "answer_labels": dict(labels),
        "answer_review_pending": labels[
            "review_required"
        ]
    }


overall = summarize(rows)

by_category = {
    category: summarize([
        row for row in rows
        if row["category"] == category
    ])
    for category in dict.fromkeys(
        row["category"] for row in rows
    )
}

temporal_cases = [
    row for row in rows
    if row["category"] == "temporal_search"
]

temporal_recall_ceiling = mean([
    min(5, row["reference_count"])
    / row["reference_count"]
    for row in temporal_cases
])

output = {
    "evaluation_type": "frozen_end_to_end_benchmark",
    "benchmark_sha256": manifest["benchmark_sha256"],
    "evaluation_status": "answer_review_pending",
    "configuration": predictions["configuration"],
    "initialization_seconds": predictions[
        "initialization_seconds"
    ],
    "total_execution_seconds": predictions[
        "total_execution_seconds"
    ],
    "overall": overall,
    "by_category": by_category,
    "temporal_macro_recall_ceiling_at_5": (
        temporal_recall_ceiling
    ),
    "routing_errors": [
        row["id"] for row in rows
        if not row["route_correct"]
    ],
    "per_query": rows,
    "limitations": [
        "Ranking metrics use final returned source order, "
        "not raw retrieval rankings.",
        "Multi-step and negative queries are excluded "
        "from ranking metrics.",
        "Precision@5 uses a fixed denominator of five.",
        "Evidence metrics exclude negative reference sets.",
        "Temporal answer labels measure evidence completeness.",
        "Structured answer labels are provisional.",
        "Safe abstention is a status-based proxy.",
        "Semantic and NDC answers require content review.",
        "Latency is measured from one sequential run."
    ]
}

OUTPUT.write_text(
    json.dumps(output, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

REVIEW.write_text(
    "\n".join(review),
    encoding="utf-8"
)

print("\n=== OVERALL METRICS ===")
print(json.dumps(overall, indent=2))

print("\n=== CATEGORY METRICS ===")

for category, metrics in by_category.items():

    print("\n", category)

    for key in [
        "queries",
        "routing_accuracy",
        "macro_evidence_precision",
        "macro_evidence_recall",
        "macro_evidence_f1",
        "exact_evidence_set_accuracy",
        "hit_at_5",
        "mrr_at_5",
        "mean_latency_ms",
        "answer_labels"
    ]:
        print(f"  {key}: {metrics[key]}")

print("\n=== TEMPORAL RECALL CEILING ===")
print(temporal_recall_ceiling)

print("\n=== ROUTING ERRORS ===")
print(output["routing_errors"])

print("\n=== SAVED FILES ===")
print(OUTPUT)
print(REVIEW)

print("\nAnswer quality review still pending.")
