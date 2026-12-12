import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "extraction")
)


import sqlite3
import json
import time
from collections import defaultdict, Counter
from text_alignment import find_text_span

DB_PATH = "data/processed/supplytrace.db"


def main():

    start_time = time.perf_counter()

    print("DRUG COVERAGE ANALYSIS", flush=True)
    print("=" * 65)

    conn = sqlite3.connect(DB_PATH)

    # Step 1: Load recall documents
    print("\n[1/4] Loading recall documents...", flush=True)

    documents = conn.execute("""
        SELECT document_id, metadata_json, text
        FROM documents
        WHERE source_type = 'drug_recall'
          AND duplicate_of IS NULL
    """).fetchall()

    print(f"Loaded {len(documents):,} documents.")

    # Step 2: Load only drug entities
    print("\n[2/4] Loading drug entities...", flush=True)

    entities = conn.execute("""
        SELECT document_id, entity_text,
               start_char, end_char
        FROM entities
        WHERE entity_type = 'DRUG'
    """).fetchall()

    conn.close()

    print(f"Loaded {len(entities):,} drug mentions.")

    # Step 3: Build lookup dictionary
    print("\n[3/4] Building entity lookup...", flush=True)

    entity_lookup = defaultdict(list)

    for doc_id, entity, start, end in entities:

        entity_lookup[doc_id].append(
            (entity, start, end)
        )

    print("Entity lookup completed.")

    # Step 4: Analyse coverage
    print("\n[4/4] Analysing coverage...", flush=True)

    counts = Counter()
    missing_examples = []

    for i, (doc_id, metadata_json, text) in enumerate(
        documents, start=1
    ):

        metadata = json.loads(metadata_json)
        record = metadata.get("original_record", {})
        openfda = record.get("openfda") or {}

        has_metadata = bool(openfda.get("generic_name"))

        description = record.get("product_description") or ""

        span = find_text_span(text, description)

        if span is not None:
            description_start, description_end = span
        else:
            description_start = -1
            description_end = -1
        
        drugs = set()

        if description_start >= 0:

            for entity, start, end in entity_lookup.get(
                doc_id, []
            ):

                if (
                    start >= description_start
                    and end <= description_end
                ):

                    drugs.add(entity.casefold())

        counts["total"] += 1

        if description_start < 0:
            counts["description_not_located"] += 1

        if has_metadata:

            counts["with_metadata"] += 1

            if drugs:
                counts["with_metadata_and_ner"] += 1

        else:

            counts["without_metadata"] += 1

            if description_start < 0:

                counts["without_metadata_unlocatable"] += 1

            elif drugs:

                counts["without_metadata_with_ner"] += 1

            else:

                counts["without_metadata_without_ner"] += 1

                if len(missing_examples) < 10:

                    missing_examples.append(
                        (doc_id, description[:300])
                    )

        if i % 1000 == 0 or i == len(documents):

            print(
                f"Processed {i:,}/{len(documents):,}",
                flush=True
            )

    # Final results
    print("\n" + "=" * 65)
    print("FINAL RESULTS")
    print("=" * 65)

    labels = {
        "total": "Total recall records",
        "with_metadata": "With generic name",
        "without_metadata": "Without generic name",
        "with_metadata_and_ner": "With metadata and detected drug",
        "without_metadata_with_ner": "Missing metadata but drug detected",
        "without_metadata_without_ner": "Missing metadata and no drug detected",
        "without_metadata_unlocatable": "Missing metadata and description not located",
        "description_not_located": "Total descriptions not located",
    }

    for key, label in labels.items():

        print(f"{label}: {counts[key]:,}")

    missing = counts["without_metadata"]
    recovered = counts["without_metadata_with_ner"]
    combined = counts["with_metadata"] + recovered

    if missing:

        print(
            f"\nCandidate recovery rate: "
            f"{recovered / missing * 100:.2f}%"
        )

    if counts["total"]:

        print(
            f"Combined candidate coverage: "
            f"{combined / counts['total'] * 100:.2f}%"
        )

    print("\nEXAMPLES WITHOUT DETECTED DRUGS")
    print("-" * 65)

    for doc_id, description in missing_examples:

        print("\nDocument:", doc_id)
        print("Description:", description)

    elapsed = time.perf_counter() - start_time

    print(f"\nTotal execution time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    main()
