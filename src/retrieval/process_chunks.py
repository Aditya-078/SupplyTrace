
import argparse
import sqlite3
import time

from collections import Counter
from transformers import AutoTokenizer

from chunk_documents import (
    chunk_document,
    MODEL_NAME,
    CHUNK_SIZE,
    CHUNK_OVERLAP
)


DB_PATH = "data/processed/supplytrace.db"


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--all", action="store_true")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--force", action="store_true")

    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME,
        use_fast=True
    )

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    query = """
        SELECT
            document_id,
            source_type,
            text,
            content_hash
        FROM documents
        WHERE duplicate_of IS NULL
          AND text IS NOT NULL
          AND TRIM(text) != ''
        ORDER BY document_id
    """

    if args.all:
        documents = conn.execute(query).fetchall()
    else:
        documents = conn.execute(
            query + " LIMIT ?",
            (args.limit,)
        ).fetchall()

    # Remove chunks belonging to documents
    # that are no longer eligible for indexing.

    conn.execute("""
        DELETE FROM chunks
        WHERE document_id NOT IN (
            SELECT document_id
            FROM documents
            WHERE duplicate_of IS NULL
              AND text IS NOT NULL
              AND TRIM(text) != ''
        )
    """)

    conn.commit()

    print("SUPPLYTRACE CHUNK PROCESSING")
    print("=" * 70)

    print("Documents selected:", len(documents))
    print("Tokenizer:", MODEL_NAME)
    print("Chunk size:", CHUNK_SIZE)
    print("Chunk overlap:", CHUNK_OVERLAP)
    print("Force rebuild:", args.force)

    start_time = time.perf_counter()

    processed = 0
    skipped = 0
    generated = 0

    source_counts = Counter()

    try:

        for i, document in enumerate(documents, 1):

            document_id, source_type, text, content_hash = document

            existing = conn.execute("""
                SELECT
                    COUNT(*),
                    SUM(
                        CASE WHEN content_hash = ?
                          AND tokenizer_name = ?
                          AND chunk_size = ?
                          AND chunk_overlap = ?
                        THEN 1 ELSE 0 END
                    )
                FROM chunks
                WHERE document_id = ?
            """, (
                content_hash,
                MODEL_NAME,
                CHUNK_SIZE,
                CHUNK_OVERLAP,
                document_id
            )).fetchone()

            existing_count, matching_count = existing

            if (
                not args.force
                and existing_count > 0
                and existing_count == matching_count
            ):

                skipped += 1

            else:

                chunks = chunk_document(
                    document_id,
                    text,
                    tokenizer
                )

                if not chunks:
                    raise ValueError(
                        f"No chunks for {document_id}"
                    )

                rows = []

                for chunk in chunks:

                    assert (
                        text[
                            chunk["start_char"]:
                            chunk["end_char"]
                        ] == chunk["text"]
                    )

                    actual_tokens = len(
                        tokenizer(
                            chunk["text"],
                            add_special_tokens=True,
                            truncation=False,
                            verbose=False
                        )["input_ids"]
                    )

                    assert actual_tokens <= 256, (
                        f"Token limit exceeded: "
                        f"{chunk['chunk_id']}"
                    )

                    rows.append((
                        chunk["chunk_id"],
                        document_id,
                        chunk["chunk_index"],
                        chunk["text"],
                        chunk["start_char"],
                        chunk["end_char"],
                        chunk["token_count"],
                        MODEL_NAME,
                        CHUNK_SIZE,
                        CHUNK_OVERLAP,
                        content_hash
                    ))

                conn.execute("""
                    DELETE FROM chunks
                    WHERE document_id = ?
                """, (document_id,))

                conn.executemany("""
                    INSERT INTO chunks (
                        chunk_id,
                        document_id,
                        chunk_index,
                        text,
                        start_char,
                        end_char,
                        token_count,
                        tokenizer_name,
                        chunk_size,
                        chunk_overlap,
                        content_hash
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, rows)

                processed += 1
                generated += len(rows)

                source_counts[source_type] += len(rows)

            if i % 500 == 0:

                conn.commit()

                elapsed = time.perf_counter() - start_time

                print(
                    f"Progress: {i:,}/{len(documents):,} | "
                    f"Generated: {generated:,} | "
                    f"Skipped: {skipped:,} | "
                    f"Elapsed: {elapsed:.2f}s"
                )

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        elapsed = time.perf_counter() - start_time

        total_chunks = conn.execute("""
            SELECT COUNT(*) FROM chunks
        """).fetchone()[0]

        conn.close()

    print("\nFINAL RESULTS")
    print("=" * 70)

    print(f"Documents selected: {len(documents):,}")
    print(f"Documents processed: {processed:,}")
    print(f"Documents skipped: {skipped:,}")
    print(f"New chunks generated: {generated:,}")
    print(f"Total stored chunks: {total_chunks:,}")

    print("\nNEW CHUNKS BY SOURCE")

    for source, count in source_counts.items():
        print(f"{source}: {count:,}")

    print(f"\nTotal processing time: {elapsed:.2f}s")

    if documents:
        print(
            "Average time per selected document:",
            f"{elapsed / len(documents):.4f}s"
        )


if __name__ == "__main__":
    main()
