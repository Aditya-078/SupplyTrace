import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "extraction")
)


import sqlite3

from extract_text_relationships import (
    extract_text_relationships
)

DB_PATH = "data/processed/supplytrace.db"


def main():

    with sqlite3.connect(DB_PATH) as conn:

        rows = conn.execute("""
            SELECT document_id,
                   source_type,
                   metadata_json,
                   text
            FROM documents
            WHERE source_type = 'drug_recall'
              AND duplicate_of IS NULL
            ORDER BY document_id
            LIMIT 100
        """).fetchall()

    total = 0
    aligned = 0
    unaligned = 0
    invalid = 0

    print("RELATIONSHIP EVIDENCE VALIDATION")
    print("=" * 65)

    for doc_id, source_type, metadata, text in rows:

        relationships = extract_text_relationships(
            doc_id,
            source_type,
            metadata,
            text
        )

        for relationship in relationships:

            total += 1

            start = relationship["evidence_start"]
            end = relationship["evidence_end"]
            evidence = relationship["evidence_text"]

            if start is None or end is None:

                unaligned += 1

            elif text[start:end] == evidence:

                aligned += 1

            else:

                invalid += 1

    print("Documents tested:", len(rows))
    print("Relationships tested:", total)
    print("Valid evidence spans:", aligned)
    print("Missing evidence spans:", unaligned)
    print("Invalid evidence spans:", invalid)

    if total:

        print(
            "Evidence alignment rate:",
            f"{aligned / total * 100:.2f}%"
        )


if __name__ == "__main__":
    main()
