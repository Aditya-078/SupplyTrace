import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "retrieval"))

import sqlite3
import time

from indexing import (
    chunk_document,
    MODEL_NAME,
    CHUNK_SIZE,
    CHUNK_OVERLAP
)

from transformers import AutoTokenizer

DB_PATH = "data/processed/supplytrace.db"


def main():

    start = time.perf_counter()

    conn = sqlite3.connect(DB_PATH)

    print("SUPPLYTRACE CHUNK VALIDATION")
    print("=" * 70)

    checks = {
        "Invalid evidence offsets": """
            SELECT COUNT(*)
            FROM chunks c
            JOIN documents d
                ON c.document_id = d.document_id
            WHERE c.start_char < 0
               OR c.end_char > LENGTH(d.text)
               OR c.end_char <= c.start_char
               OR SUBSTR(
                    d.text,
                    c.start_char + 1,
                    c.end_char - c.start_char
               ) != c.text
        """,

        "Outdated content hashes": """
            SELECT COUNT(*)
            FROM chunks c
            JOIN documents d
                ON c.document_id = d.document_id
            WHERE c.content_hash != d.content_hash
        """,

        "Invalid token counts": """
            SELECT COUNT(*)
            FROM chunks
            WHERE token_count <= 0
               OR token_count > chunk_size
        """,

        "Chunks from duplicate or empty documents": """
            SELECT COUNT(*)
            FROM chunks c
            JOIN documents d
                ON c.document_id = d.document_id
            WHERE d.duplicate_of IS NOT NULL
               OR d.text IS NULL
               OR TRIM(d.text) = ''
        """,

        "Missing chunk indices": """
            SELECT COUNT(*)
            FROM (
                SELECT document_id
                FROM chunks
                GROUP BY document_id
                HAVING MIN(chunk_index) != 0
                    OR MAX(chunk_index) + 1 != COUNT(*)
            )
        """,

        "Documents without chunks": """
            SELECT COUNT(*)
            FROM documents d
            WHERE d.duplicate_of IS NULL
              AND d.text IS NOT NULL
              AND TRIM(d.text) != ''
              AND NOT EXISTS (
                  SELECT 1
                  FROM chunks c
                  WHERE c.document_id = d.document_id
              )
        """
    }

    failures = 0

    for name, query in checks.items():

        count = conn.execute(query).fetchone()[0]

        failures += count

        print(f"{name}: {count}")

    configuration_errors = conn.execute("""
        SELECT COUNT(*)
        FROM chunks
        WHERE tokenizer_name != ?
           OR chunk_size != ?
           OR chunk_overlap != ?
    """, (
        MODEL_NAME,
        CHUNK_SIZE,
        CHUNK_OVERLAP
    )).fetchone()[0]

    failures += configuration_errors

    print("Configuration mismatches:", configuration_errors)

    print("\nCHUNK STATISTICS")
    print("=" * 70)

    stats = conn.execute("""
        SELECT
            COUNT(*),
            MIN(token_count),
            MAX(token_count),
            AVG(token_count)
        FROM chunks
    """).fetchone()

    print("Total chunks:", stats[0])
    print("Minimum tokens:", stats[1])
    print("Maximum tokens:", stats[2])
    print("Average tokens:", round(stats[3], 2))

    print("\nDATABASE VALIDATION")
    print("=" * 70)

    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    foreign_keys = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    print("Database integrity:", integrity)
    print("Foreign key violations:", len(foreign_keys))

    failures += len(foreign_keys)

    if integrity != "ok":
        failures += 1

    print("\nFULL-CORPUS RECONSTRUCTION TEST")
    print("=" * 70)

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME,
        use_fast=True
    )

    documents = conn.execute("""
        SELECT document_id, text
        FROM documents
        WHERE duplicate_of IS NULL
          AND text IS NOT NULL
          AND TRIM(text) != ''
        ORDER BY document_id
    """).fetchall()

    reconstruction_errors = 0
    token_limit_errors = 0

    for i, (document_id, text) in enumerate(documents, 1):

        expected = chunk_document(
            document_id,
            text,
            tokenizer
        )

        stored = conn.execute("""
            SELECT chunk_id, text, start_char,
                   end_char, token_count
            FROM chunks
            WHERE document_id = ?
            ORDER BY chunk_index
        """, (document_id,)).fetchall()

        expected_rows = [
            (
                c["chunk_id"],
                c["text"],
                c["start_char"],
                c["end_char"],
                c["token_count"]
            )
            for c in expected
        ]

        if stored != expected_rows:
            reconstruction_errors += 1

        for row in stored:

            actual_tokens = len(
                tokenizer(
                    row[1],
                    add_special_tokens=True,
                    truncation=False,
                    verbose=False
                )["input_ids"]
            )

            if actual_tokens > 256:
                token_limit_errors += 1

        if i % 2000 == 0:
            print(f"Validated {i:,}/{len(documents):,}")

    failures += reconstruction_errors
    failures += token_limit_errors

    print("Documents validated:", len(documents))
    print("Reconstruction errors:", reconstruction_errors)
    print("Model token limit violations:", token_limit_errors)

    print("\nFINAL VALIDATION")
    print("=" * 70)

    print("Total detected issues:", failures)

    print(
        "Validation status:",
        "PASSED" if failures == 0 else "FAILED"
    )

    print(
        "Validation time:",
        round(time.perf_counter() - start, 2),
        "seconds"
    )

    conn.close()

    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
