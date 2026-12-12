import sqlite3
import json
import re
from collections import Counter

DB_PATH = "data/processed/supplytrace.db"


def normalize(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def main():

    counts = Counter()
    examples = []

    with sqlite3.connect(DB_PATH) as conn:

        rows = conn.execute("""
            SELECT document_id, metadata_json, text
            FROM documents
            WHERE source_type = 'drug_recall'
              AND duplicate_of IS NULL
        """)

        for doc_id, metadata_json, text in rows:

            counts["total"] += 1

            metadata = json.loads(metadata_json)
            record = metadata.get("original_record", {})

            description = record.get("product_description") or ""

            if not description.strip():

                counts["empty_description"] += 1

            elif description in text:

                counts["exact_match"] += 1

            elif normalize(description) in normalize(text):

                counts["normalized_match"] += 1

            else:

                counts["unresolved"] += 1

                if len(examples) < 5:

                    examples.append(
                        (doc_id, description, text)
                    )

    print("DOCUMENT ALIGNMENT ANALYSIS")
    print("=" * 65)

    for key, value in counts.items():

        print(f"{key}: {value:,}")

    print("\nUNRESOLVED EXAMPLES")
    print("=" * 65)

    for doc_id, description, text in examples:

        print("\nDocument:", doc_id)

        print("\nOriginal description:")
        print(repr(description[:500]))

        print("\nIngested text:")
        print(repr(text[:1500]))

        print("-" * 65)


if __name__ == "__main__":
    main()