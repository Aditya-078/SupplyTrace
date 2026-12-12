
import argparse
import sqlite3
import time

DB_PATH = "data/processed/supplytrace.db"


def search_relationships(entity, predicate=None, top_k=10):

    entity = " ".join(entity.casefold().split())

    if not entity:
        return []

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    sql = """
        SELECT
            r.document_id,
            r.subject_text,
            r.subject_type,
            r.predicate,
            r.object_text,
            r.object_type,
            r.evidence_text,
            r.evidence_field,
            r.evidence_start,
            r.evidence_end,
            r.extraction_method,
            d.source_type,
            d.source_url,
            d.published_at

        FROM relationships r

        JOIN documents d
            ON r.document_id = d.document_id

        WHERE (
            r.subject_normalized = ?
            OR r.object_normalized = ?
        )

        AND d.duplicate_of IS NULL
    """

    params = [entity, entity]

    if predicate:
        sql += " AND r.predicate = ?"
        params.append(predicate.upper())

    sql += """
        ORDER BY
            d.published_at DESC,
            r.relationship_id
        LIMIT ?
    """

    params.append(top_k)

    with sqlite3.connect(DB_PATH) as conn:

        conn.row_factory = sqlite3.Row

        rows = conn.execute(sql, params).fetchall()

    return [dict(row) for row in rows]


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--entity", required=True)
    parser.add_argument("--predicate", default=None)
    parser.add_argument("--top-k", type=int, default=5)

    args = parser.parse_args()

    start = time.perf_counter()

    results = search_relationships(
        args.entity,
        predicate=args.predicate,
        top_k=args.top_k
    )

    elapsed = (time.perf_counter() - start) * 1000

    print("\nRELATIONSHIP SEARCH RESULTS")
    print("=" * 60)

    print("Entity:", args.entity)
    print("Predicate:", args.predicate or "ALL")
    print("Returned relationships:", len(results))
    print(f"Search time: {elapsed:.2f} ms")

    for rank, result in enumerate(results, 1):

        print("\n" + "-" * 60)
        print("Rank:", rank)

        print(
            result["subject_text"],
            "--" + result["predicate"] + "-->",
            result["object_text"]
        )

        print("Document ID:", result["document_id"])
        print("Source type:", result["source_type"])
        print("Source URL:", result["source_url"])
        print("Method:", result["extraction_method"])
        print("Evidence:", result["evidence_text"])


if __name__ == "__main__":
    main()

