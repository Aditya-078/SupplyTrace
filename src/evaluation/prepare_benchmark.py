import json
import sqlite3
import random
from pathlib import Path

DB_PATH = Path("data/processed/supplytrace.db")
OUTPUT = Path("data/evaluation/benchmark_draft.json")

SEED = 42
rng = random.Random(SEED)

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

rows = conn.execute("""
    SELECT document_id, source_type,
           published_at, text, metadata_json
    FROM documents
    WHERE duplicate_of IS NULL
    ORDER BY document_id
""").fetchall()

documents = []

for row in rows:
    document = dict(row)
    document["record"] = json.loads(
        document["metadata_json"] or "{}"
    ).get("original_record", {})

    documents.append(document)

recalls = [
    d for d in documents
    if d["source_type"] == "drug_recall"
    and d["record"].get("recall_number")
]

shortages = [
    d for d in documents
    if d["source_type"] == "drug_shortage"
    and d["record"].get("package_ndc")
]

# Exclude known development examples.
excluded_recalls = {
    "D-0232-2019",
    "D-0250-2021",
    "D-9998-2026",
    "D-9999-1900"
}

recalls = [
    d for d in recalls
    if d["record"]["recall_number"]
    not in excluded_recalls
]

benchmark = []


def add_case(category, query, expected, ids,
             review_required=False):

    benchmark.append({
        "id": f"Q{len(benchmark) + 1:03d}",
        "category": category,
        "query": query,
        "expected_answer": expected,
        "relevant_document_ids": sorted(set(ids)),
        "review_required": review_required
    })


# -------------------------------------------------
# 1. EXACT LOOKUP: 10 queries
# -------------------------------------------------

selected_recalls = rng.sample(recalls, 5)

for d in selected_recalls:
    record = d["record"]
    identifier = record["recall_number"]

    matches = [
        item["document_id"]
        for item in documents
        if item["source_type"] == "drug_recall"
        and item["record"].get("recall_number")
        == identifier
    ]

    add_case(
        "exact_lookup",
        f"Retrieve FDA recall {identifier}",
        {
            "recall_number": identifier,
            "recalling_firm": record.get("recalling_firm"),
            "classification": record.get("classification")
        },
        matches
    )

ndcs = sorted({
    d["record"]["package_ndc"]
    for d in shortages
    if isinstance(d["record"]["package_ndc"], str)
})

for ndc in rng.sample(ndcs, 5):

    matches = [
        d for d in shortages
        if d["record"]["package_ndc"] == ndc
    ]

    add_case(
        "exact_lookup",
        f"Find drug shortage records for NDC {ndc}",
        {
            "package_ndc": ndc,
            "shortage_records": [
                {
                    "drug": d["record"].get("generic_name"),
                    "status": d["record"].get("status")
                }
                for d in matches
            ]
        },
        [d["document_id"] for d in matches]
    )


# -------------------------------------------------
# 2. RELATIONSHIP SEARCH: 10 queries
# -------------------------------------------------

used_ids = {
    d["record"]["recall_number"]
    for d in selected_recalls
}

fields = [
    (
        "reason_for_recall",
        "What was the reason for recall {}?"
    ),
    (
        "classification",
        "What is the classification of recall {}?"
    ),
    (
        "recalling_firm",
        "Which company issued recall {}?"
    ),
    (
        "status",
        "What is the status of recall {}?"
    )
]

for i in range(10):

    field, template = fields[i % len(fields)]

    candidates = [
        d for d in recalls
        if d["record"].get(field)
        and d["record"]["recall_number"] not in used_ids
    ]

    d = rng.choice(candidates)
    record = d["record"]
    identifier = record["recall_number"]

    used_ids.add(identifier)

    add_case(
        "relationship_search",
        template.format(identifier),
        {
            "recall_number": identifier,
            "field": field,
            "value": record[field]
        },
        [d["document_id"]]
    )


# -------------------------------------------------
# 3. TEMPORAL SEARCH: 10 queries
# -------------------------------------------------

keywords = [
    ("Amoxicillin", 2018, 2022),
    ("Ibuprofen", 2015, 2020),
    ("Metformin", 2019, 2022),
    ("Lidocaine", 2021, 2024),
    ("Atorvastatin", 2016, 2021),
    ("Insulin", 2020, 2025),
    ("Aspirin", 2014, 2019),
    ("Gabapentin", 2017, 2023),
    ("Omeprazole", 2018, 2024),
    ("Ciprofloxacin", 2015, 2023)
]

for drug, start, end in keywords:

    matches = [
        d for d in documents
        if d["source_type"] == "drug_recall"
        and d["published_at"]
        and start <= int(d["published_at"][:4]) <= end
        and drug.casefold() in (
            str(d["record"].get(
                "product_description", ""
            )).casefold()
        )
    ]

    add_case(
        "temporal_search",
        f"Find {drug} recalls published between "
        f"{start} and {end}",
        {
            "drug": drug,
            "start_year": start,
            "end_year": end,
            "matching_records": len(matches)
        },
        [d["document_id"] for d in matches],
        review_required=True
    )


# -------------------------------------------------
# 4. NEGATIVE TESTS: 10 queries
# -------------------------------------------------

existing_recall_ids = {
    d["record"].get("recall_number")
    for d in documents
    if d["source_type"] == "drug_recall"
}

missing_ids = [
    "D-8765-1901",
    "D-7654-1902",
    "D-6543-1903",
    "D-5432-1904",
    "D-4321-1905"
]

for identifier in missing_ids:

    assert identifier not in existing_recall_ids

    add_case(
        "insufficient_evidence",
        f"Retrieve recall {identifier}",
        {"expected_status": "insufficient_evidence"},
        []
    )

unsupported_queries = [
    "Explain how to play chess",
    "Recommend a movie for tonight",
    "Write a poem about winter",
    "Calculate the area of a triangle",
    "Explain the rules of basketball"
]

for query in unsupported_queries:
    add_case(
        "unsupported",
        query,
        {"expected_status": "unsupported"},
        []
    )


# -------------------------------------------------
# SAVE DRAFT
# -------------------------------------------------

assert len(benchmark) == 40
assert len({q["query"] for q in benchmark}) == 40

OUTPUT.write_text(
    json.dumps({
        "benchmark_status": "draft",
        "seed": SEED,
        "ground_truth_method":
            "Original FDA records and manual review",
        "queries": benchmark
    }, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print(f"\nCreated: {OUTPUT}")
print(f"Total queries: {len(benchmark)}")

for case in benchmark:
    print(
        f"{case['id']} | "
        f"{case['category']} | "
        f"{case['query']} | "
        f"Relevant: {len(case['relevant_document_ids'])}"
    )

conn.close()
