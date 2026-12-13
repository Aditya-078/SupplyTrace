

import argparse
import sqlite3
import time

import os

DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)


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


def relationship_main():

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


import argparse
import sqlite3
import time

import os

DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)


def search_temporal(
    query,
    start_year,
    end_year,
    source_type=None,
    top_k=5
):

    if start_year > end_year:
        raise ValueError("Invalid year range")

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    sql = """
        SELECT
            document_id,
            title,
            source_type,
            published_at,
            source_url,
            text
        FROM documents
        WHERE duplicate_of IS NULL

        AND LOWER(text) LIKE ?

        AND SUBSTR(
            REPLACE(published_at, '-', ''),
            1, 4
        ) BETWEEN ? AND ?
    """

    params = [
        f"%{query.lower()}%",
        str(start_year),
        str(end_year)
    ]

    if source_type:

        sql += " AND source_type = ?"
        params.append(source_type)

    sql += """
        ORDER BY
            REPLACE(published_at, '-', '') DESC,
            document_id
        LIMIT ?
    """

    params.append(top_k)

    with sqlite3.connect(DB_PATH) as conn:

        conn.row_factory = sqlite3.Row

        rows = conn.execute(sql, params).fetchall()

    return [dict(row) for row in rows]


def temporal_main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--query", required=True)
    parser.add_argument("--start-year", type=int, required=True)
    parser.add_argument("--end-year", type=int, required=True)
    parser.add_argument("--source-type", default=None)
    parser.add_argument("--top-k", type=int, default=5)

    args = parser.parse_args()

    start = time.perf_counter()

    results = search_temporal(
        args.query,
        args.start_year,
        args.end_year,
        args.source_type,
        args.top_k
    )

    elapsed = (time.perf_counter() - start) * 1000

    print("\nTEMPORAL SEARCH RESULTS")
    print("=" * 60)

    print("Query:", args.query)
    print("Period:", args.start_year, "-", args.end_year)
    print("Returned results:", len(results))
    print(f"Search time: {elapsed:.2f} ms")

    for rank, result in enumerate(results, 1):

        print("\n" + "-" * 60)
        print("Rank:", rank)
        print("Document ID:", result["document_id"])
        print("Title:", result["title"])
        print("Published at:", result["published_at"])
        print("Source:", result["source_type"])
        print("Source URL:", result["source_url"])
        print("Evidence:", result["text"][:600])


if __name__ == "__main__":
    import sys
    commands = {"relationship": relationship_main, "temporal": temporal_main}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print("Usage: structured.py {relationship|temporal} [options]")
        sys.exit(1)
    command = sys.argv.pop(1)
    commands[command]()
