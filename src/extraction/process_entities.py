
import sqlite3
import time
import argparse
from collections import Counter

from extract_entities import extract_entities


DB_PATH = "data/processed/supplytrace.db"


def normalize_text(text):
    """Normalize entity names for consistent matching."""
    return " ".join(text.casefold().split())


def process_documents(limit=None):

    start_time = time.perf_counter()
    total_entities = 0
    entity_counts = Counter()

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        documents = []

        # Retrieve documents from each source type.
        source_types = [
            "drug_recall",
            "drug_shortage",
            "regulatory_report",
        ]

        for source_type in source_types:

            query = """
                SELECT document_id, title, text, source_type
                FROM documents
                WHERE source_type = ?
                  AND duplicate_of IS NULL
                  AND text IS NOT NULL
                  AND LENGTH(TRIM(text)) > 0
                ORDER BY document_id
            """

            params = [source_type]

            if limit is not None:
                query += " LIMIT ?"
                params.append(limit)

            documents.extend(
                conn.execute(query, params).fetchall()
            )

        print("Documents selected:", len(documents))

        for index, document in enumerate(documents, 1):

            document_id, title, text, source_type = document

            entities = extract_entities(text)

            # Replace previous extractions for this document.
            conn.execute(
                "DELETE FROM entities WHERE document_id = ?",
                (document_id,),
            )

            records = []

            for entity in entities:

                # Verify character offsets.
                assert text[
                    entity["start"]:entity["end"]
                ] == entity["text"]

                records.append((
                    document_id,
                    entity["text"],
                    entity["label"],
                    normalize_text(entity["text"]),
                    entity["start"],
                    entity["end"],
                    entity["method"],
                ))

                entity_counts[entity["label"]] += 1

            conn.executemany("""
                INSERT INTO entities (
                    document_id,
                    entity_text,
                    entity_type,
                    normalized_text,
                    start_char,
                    end_char,
                    extraction_method
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, records)

            total_entities += len(entities)

            if limit is not None or index % 100 == 0:
                print(
                    f"[{index}/{len(documents)}] "
                    f"{source_type} | "
                    f"{len(entities)} entities"
                )

            if index % 100 == 0:
                conn.commit()

        conn.commit()

    elapsed = time.perf_counter() - start_time

    print("\nEXTRACTION SUMMARY")
    print("=" * 50)
    print("Documents processed:", len(documents))
    print("Entities extracted:", total_entities)
    print(f"Processing time: {elapsed:.2f} seconds")

    if documents:
        print(
            f"Average time per document: "
            f"{elapsed / len(documents):.4f} seconds"
        )

    print("\nENTITY DISTRIBUTION:")

    for label, count in entity_counts.most_common():
        print(f"  {label:20s} {count}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Maximum documents per source type",
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all nonduplicate documents",
    )

    args = parser.parse_args()

    process_documents(
        limit=None if args.all else args.limit
    )
