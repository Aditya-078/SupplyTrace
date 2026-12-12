
import sqlite3

DB_PATH = "data/processed/supplytrace.db"


def main():

    with sqlite3.connect(DB_PATH) as conn:

        print("RELATIONSHIP DATABASE VALIDATION")
        print("=" * 70)

        total = conn.execute("""
            SELECT COUNT(*)
            FROM relationships
        """).fetchone()[0]

        documents = conn.execute("""
            SELECT COUNT(DISTINCT document_id)
            FROM relationships
        """).fetchone()[0]

        predicates = conn.execute("""
            SELECT COUNT(DISTINCT predicate)
            FROM relationships
        """).fetchone()[0]

        print("Total relationships:", total)
        print("Documents with relationships:", documents)
        print("Distinct predicates:", predicates)

        # Database integrity

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        print("\nDATABASE INTEGRITY")
        print("-" * 70)

        print("Integrity check:", integrity)
        print("Foreign key violations:", len(violations))

        # Evidence validation

        evidence = conn.execute("""
            SELECT
                COUNT(*),
                SUM(
                    CASE
                        WHEN r.evidence_start >= 0
                         AND r.evidence_end > r.evidence_start
                         AND r.evidence_end <= LENGTH(d.text)
                         AND SUBSTR(
                            d.text,
                            r.evidence_start + 1,
                            r.evidence_end - r.evidence_start
                         ) = r.evidence_text
                        THEN 1
                        ELSE 0
                    END
                )
            FROM relationships r
            JOIN documents d
                ON r.document_id = d.document_id
            WHERE r.evidence_start IS NOT NULL
               OR r.evidence_end IS NOT NULL
        """).fetchone()

        checked = evidence[0]
        valid = evidence[1] or 0

        print("\nEVIDENCE VALIDATION")
        print("-" * 70)

        print("Relationships with offsets:", checked)
        print("Valid evidence spans:", valid)
        print("Invalid evidence spans:", checked - valid)

        # Extraction methods

        print("\nEXTRACTION METHODS")
        print("-" * 70)

        for method, count in conn.execute("""
            SELECT extraction_method, COUNT(*)
            FROM relationships
            GROUP BY extraction_method
            ORDER BY COUNT(*) DESC
        """):

            print(f"{method}: {count:,}")

        # Sample stored relationships

        print("\nSAMPLE STORED RELATIONSHIPS")
        print("-" * 70)

        rows = conn.execute("""
            SELECT subject_text,
                   predicate,
                   object_text,
                   extraction_method
            FROM relationships
            ORDER BY relationship_id
            LIMIT 10
        """)

        for subject, predicate, obj, method in rows:

            print(
                f"{subject} --[{predicate}]--> "
                f"{obj[:150]} ({method})"
            )


if __name__ == "__main__":
    main()
