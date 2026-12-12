import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "extraction")
)


import sqlite3
import time
from collections import Counter

from extract_dependency_relationships import (
    extract_dependency_relationships
)

DB_PATH = "data/processed/supplytrace.db"


def main():

    start_time = time.perf_counter()

    with sqlite3.connect(DB_PATH) as conn:

        documents = conn.execute("""
            SELECT document_id, title, text
            FROM documents
            WHERE source_type = 'regulatory_report'
              AND duplicate_of IS NULL
        """).fetchall()

    print("REGULATORY RELATIONSHIP EXTRACTION")
    print("=" * 70)

    total_relationships = 0
    valid_evidence = 0
    predicate_counts = Counter()

    for doc_id, title, text in documents:

        print("\nDocument ID:", doc_id)
        print("Title:", title)
        print("Text length:", len(text))

        relationships = extract_dependency_relationships(
            doc_id,
            text
        )

        print("Relationships extracted:", len(relationships))
        print("-" * 70)

        for relationship in relationships:

            total_relationships += 1

            predicate_counts[
                relationship["predicate"]
            ] += 1

            start = relationship["evidence_start"]
            end = relationship["evidence_end"]

            evidence = relationship["evidence_text"]

            if text[start:end] == evidence:

                valid_evidence += 1

            print(
                relationship["subject_text"],
                f"--[{relationship['predicate']}]-->",
                relationship["object_text"]
            )

            print("Evidence:", evidence)
            print("Offsets:", start, end)
            print("-" * 70)

    print("\nFINAL RESULTS")
    print("=" * 70)

    print("Documents processed:", len(documents))
    print("Total relationships:", total_relationships)
    print("Valid evidence spans:", valid_evidence)

    print("\nPredicate distribution:")

    for predicate, count in predicate_counts.most_common():

        print(f"{predicate}: {count}")

    elapsed = time.perf_counter() - start_time

    print(f"\nProcessing time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    main()
