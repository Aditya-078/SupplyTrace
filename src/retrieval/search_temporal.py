
import argparse
import sqlite3
import time

DB_PATH = "data/processed/supplytrace.db"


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


def main():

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
    main()
