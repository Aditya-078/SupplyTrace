
import sqlite3
import time
import argparse
import os
from collections import Counter

from extract_relationships import (
    extract_relationships
)

from extract_text_relationships import (
    extract_text_relationships
)

from extract_dependency_relationships import (
    extract_dependency_relationships
)
from processing_state import (
    init_processing_state,
    needs_processing,
    mark_processed
)
import json
DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)

INSERT_SQL = """
INSERT INTO relationships (
    document_id,
    subject_text,
    subject_type,
    subject_normalized,
    predicate,
    object_text,
    object_type,
    object_normalized,
    evidence_text,
    evidence_start,
    evidence_end,
    evidence_field,
    extraction_method
)
VALUES (
    :document_id,
    :subject_text,
    :subject_type,
    :subject_normalized,
    :predicate,
    :object_text,
    :object_type,
    :object_normalized,
    :evidence_text,
    :evidence_start,
    :evidence_end,
    :evidence_field,
    :extraction_method
)
ON CONFLICT (
    document_id,
    subject_normalized,
    subject_type,
    predicate,
    object_normalized,
    object_type,
    extraction_method
)
DO NOTHING
"""


def process_documents(limit=None):

    start_time = time.perf_counter()

    conn = sqlite3.connect(DB_PATH)

    conn.execute("PRAGMA foreign_keys = ON")
    init_processing_state(conn)

    source_types = [
        "drug_recall",
        "drug_shortage",
        "regulatory_report",
    ]

    documents = []

    for source_type in source_types:

        query = """
            SELECT document_id,
                   source_type,
                   metadata_json,
                   text,
                   content_hash
            FROM documents
            WHERE source_type = ?
              AND duplicate_of IS NULL
              AND text IS NOT NULL
              AND TRIM(text) != ''
            ORDER BY document_id
        """

        params = [source_type]

        if limit is not None:

            query += " LIMIT ?"
            params.append(limit)

        documents.extend(
            conn.execute(query, params).fetchall()
        )

    print("RELATIONSHIP PROCESSING")
    print("=" * 70)
    print("Documents selected:", len(documents))

    total_generated = 0
    total_inserted = 0
    processed =0
    skipped = 0

    method_counts = Counter()
    predicate_counts = Counter()
    source_counts = Counter()

    try:

        for i, row in enumerate(documents, start=1):

            doc_id, source_type, metadata, text, content_hash = row
            if not needs_processing(
                conn, doc_id, "relationships", content_hash
            ):
                skipped += 1
                continue

            relationships = []

            # Method 1: Metadata extraction

            if source_type in (
                "drug_recall",
                "drug_shortage"
            ):

                relationships.extend(
                    extract_relationships(
                        doc_id,
                        source_type,
                        metadata
                    )
                )

            # Method 2: NER-based extraction

            if source_type == "drug_recall":

                relationships.extend(
                    extract_text_relationships(
                        doc_id,
                        source_type,
                        metadata,
                        text
                    )
                )

            # Method 3: Dependency extraction

            if (
                source_type == "regulatory_report"
                or not json.loads(metadata or "{}").get("original_record")
            ):

                relationships.extend(
                    extract_dependency_relationships(
                        doc_id,
                        text
                    )
                )

            total_generated += len(relationships)

            # Validate evidence offsets

            for relationship in relationships:

                start = relationship["evidence_start"]
                end = relationship["evidence_end"]

                if start is None and end is None:
                    continue

                if start is None or end is None:

                    raise ValueError(
                        f"Incomplete evidence span: {doc_id}"
                    )

                if not 0 <= start < end <= len(text):

                    raise ValueError(
                        f"Invalid evidence offsets: {doc_id}"
                    )

                if (
                    text[start:end]
                    != relationship["evidence_text"]
                ):

                    raise ValueError(
                        f"Evidence mismatch: {doc_id}"
                    )

            # Remove previous relationships
            # for the current document

            conn.execute("""
                DELETE FROM relationships
                WHERE document_id = ?
            """, (doc_id,))

            # Insert newly extracted relationships

            for relationship in relationships:

                cursor = conn.execute(
                    INSERT_SQL,
                    relationship
                )

                if cursor.rowcount == 1:

                    total_inserted += 1

                    method_counts[
                        relationship["extraction_method"]
                    ] += 1

                    predicate_counts[
                        relationship["predicate"]
                    ] += 1

                source_counts[source_type] += 1

            mark_processed(
                conn,
                doc_id,
                "relationships",
                content_hash
            )

            processed += 1

            if i % 100 == 0:

                conn.commit()
            if (
                limit is not None
                or i % 100 == 0
                or i == len(documents)
            ):

                print(
                    f"Processed {i:,}/{len(documents):,}"
                    f" | Inserted: {total_inserted:,}",
                    flush=True
                )

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()

    elapsed = time.perf_counter() - start_time

    print("\nFINAL RESULTS")
    print("=" * 70)

    print("Documents selected:", len(documents))
    print("Documents processed:", processed)
    print("Documents skipped:", skipped)
    print("Relationships generated:", total_generated)
    print("Relationships inserted:", total_inserted)

    print(
        "Duplicate relationships skipped:",
        total_generated - total_inserted
    )

    print(f"Processing time: {elapsed:.2f} seconds")

    if processed:

        print(
            "Average time per document:",
            f"{elapsed / processed:.4f} seconds"
        )

    print("\nEXTRACTION METHODS")
    print("-" * 70)

    for method, count in method_counts.most_common():

        print(f"{method}: {count:,}")

    print("\nSOURCE DISTRIBUTION")
    print("-" * 70)

    for source, count in source_counts.most_common():

        print(f"{source}: {count:,}")

    print("\nPREDICATE DISTRIBUTION")
    print("-" * 70)

    for predicate, count in predicate_counts.most_common():

        print(f"{predicate}: {count:,}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=5
    )

    parser.add_argument(
        "--all",
        action="store_true"
    )

    args = parser.parse_args()

    process_documents(
        limit=None if args.all else args.limit
    )
