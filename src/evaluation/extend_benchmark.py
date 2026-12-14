import json
import sqlite3
import re
from pathlib import Path
from collections import defaultdict

PATH = Path("data/evaluation/benchmark_draft.json")

data = json.loads(PATH.read_text(encoding="utf-8"))

# Keep the original 40 cases so rerunning is safe.
queries = data["queries"][:40]

assert len(queries) == 40

conn = sqlite3.connect("data/processed/supplytrace.db")
conn.row_factory = sqlite3.Row


def normalize(value):
    return " ".join(str(value or "").casefold().split())


def add_case(category, query, expected, ids):
    queries.append({
        "id": f"Q{len(queries) + 1:03d}",
        "category": category,
        "query": query,
        "expected_answer": expected,
        "relevant_document_ids": sorted(set(ids)),
        "review_required": True
    })


# -------------------------------------------------
# SEMANTIC QUESTIONS
# -------------------------------------------------

report_id = "cca2ddc28cac8e904136e4f8"

semantic_cases = [
    (
        "How many potential drug shortages did FDA "
        "help prevent in 2025?",
        "330",
        "Executive Summary"
    ),
    (
        "How many new drug shortages were identified "
        "in 2025?",
        "4",
        "Executive Summary"
    ),
    (
        "How many manufacturers submitted shortage "
        "notifications in 2025?",
        "167",
        "Requirement 1"
    ),
    (
        "How many potential shortage situations were "
        "reported to FDA in 2025?",
        "1424",
        "Requirement 1"
    ),
    (
        "How many submissions received expedited "
        "FDA review in 2025?",
        "224",
        "Requirement 5"
    ),
    (
        "How many inspections did FDA prioritize "
        "to address shortages in 2025?",
        "10",
        "Requirement 5"
    ),
    (
        "How many Form FDA 483s were provided "
        "to DSS in 2025?",
        "2590",
        "Requirement 4"
    ),
    (
        "How frequently did DSS contact DEA regarding "
        "potential shortages in 2025?",
        "30 occasions",
        "Requirement 6"
    ),
    (
        "Why are early manufacturing interruption "
        "notifications useful?",
        "They give FDA additional time to work with "
        "manufacturers to maintain treatment options "
        "and prevent shortages.",
        "Executive Summary"
    ),
    (
        "How can FDA address a shortage involving "
        "controlled substances?",
        "Coordinate with DEA to potentially increase "
        "a manufacturer's allocated quota.",
        "Requirement 6"
    )
]

for query, answer, section in semantic_cases:
    add_case(
        "semantic_search",
        query,
        {
            "answer": answer,
            "source_section": section
        },
        [report_id]
    )


# -------------------------------------------------
# LOAD ORIGINAL RECORDS
# -------------------------------------------------

recalls = []
shortages = []

for row in conn.execute("""
    SELECT document_id, source_type,
           published_at, metadata_json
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


# -------------------------------------------------
# COMPANY INVESTIGATIONS
# -------------------------------------------------

anchors = [
    "D-0022-2021",
    "D-0096-2022",
    "D-0548-2025",
    "D-0645-2020"
]

for identifier in anchors:

    anchor = next(
        d for d in recalls
        if d["record"].get("recall_number")
        == identifier
    )

    company = anchor["record"]["recalling_firm"]

    matches = [
        d for d in recalls
        if normalize(
            d["record"].get("recalling_firm")
        ) == normalize(company)
        and d["record"].get("recall_number")
        and d["record"]["recall_number"]
        != identifier
    ]

    add_case(
        "multi_step",
        f"Find the company responsible for recall "
        f"{identifier} and its other recalls",
        {
            "anchor_recall": identifier,
            "company": company,
            "other_recall_count": len(matches),
            "other_recall_numbers": sorted({
                d["record"]["recall_number"]
                for d in matches
            })
        },
        [anchor["document_id"]] + [
            d["document_id"] for d in matches
        ]
    )


# -------------------------------------------------
# DRUG INVESTIGATION CANDIDATES
# -------------------------------------------------

print("\n=== DRUG INVESTIGATION CANDIDATES ===")

drug_candidates = [
    "Lidocaine Hydrochloride Injection",
    "Etomidate Injection",
    "Sodium Acetate Injection",
    "Bumetanide Injection",
    "Ropivacaine Hydrochloride Injection",
    "Warfarin Sodium Tablet",
    "Everolimus Tablet",
    "Dextrose Monohydrate 5% Injection"
]

for drug in drug_candidates:

    target = normalize(drug)

    pattern = (
        r"(?<!\w)" + re.escape(target) + r"(?!\w)"
    )

    recall_matches = []

    for d in recalls:
        record = d["record"]

        description = normalize(
            record.get("product_description")
        )

        names = (record.get("openfda") or {}).get(
            "generic_name", []
        )

        if isinstance(names, str):
            names = [names]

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

    print(
        f"{drug} | "
        f"Recalls: {len(recall_matches)} | "
        f"Shortages: {len(shortage_matches)}"
    )


# -------------------------------------------------
# REGULATORY DISCREPANCY CANDIDATES
# -------------------------------------------------

groups = defaultdict(list)

for d in shortages:
    record = d["record"]

    key = tuple(
        normalize(record.get(field))
        for field in [
            "generic_name",
            "company_name",
            "package_ndc",
            "presentation",
            "update_date"
        ]
    )

    if all(key):
        groups[key].append(d)

print("\n=== DISCREPANCY CANDIDATES ===")

excluded = (
    "bupivacaine",
    "dexmedetomidine",
    "glycopyrrolate",
    "testosterone"
)

for key, items in groups.items():

    if any(name in key[0] for name in excluded):
        continue

    statuses = {
        normalize(d["record"].get("status"))
        for d in items
    } - {""}

    if len(statuses) > 1:
        print({
            "drug": key[0],
            "ndc": key[2],
            "update_date": key[4],
            "statuses": sorted(statuses),
            "document_ids": [
                d["document_id"] for d in items
            ]
        })


# -------------------------------------------------
# SAVE UPDATED DRAFT
# -------------------------------------------------

assert len(queries) == 54

data["queries"] = queries
data["benchmark_status"] = "draft"

PATH.write_text(
    json.dumps(data, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n=== NEW BENCHMARK QUESTIONS ===")

for case in queries[40:]:
    print(
        f"{case['id']} | "
        f"{case['category']} | "
        f"{case['query']} | "
        f"Relevant: {len(case['relevant_document_ids'])}"
    )

print(f"\nTotal benchmark queries: {len(queries)}")

conn.close()
