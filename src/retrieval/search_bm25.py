
import sqlite3
import time
import argparse

from bm25 import BM25


DB_PATH = "data/processed/supplytrace.db"


def load_documents():

    with sqlite3.connect(DB_PATH) as conn:

        documents = conn.execute("""
            SELECT document_id, text
            FROM documents
            WHERE duplicate_of IS NULL
              AND text IS NOT NULL
              AND TRIM(text) != ''
            ORDER BY document_id
        """).fetchall()

    return documents


def get_document(document_id):

    with sqlite3.connect(DB_PATH) as conn:

        conn.row_factory = sqlite3.Row

        document = conn.execute("""
            SELECT document_id,
                   title,
                   source_type,
                   source_url,
                   published_at,
                   text
            FROM documents
            WHERE document_id = ?
        """, (document_id,)).fetchone()

    return dict(document) if document else None


def build_index():

    print("BUILDING SUPPLYTRACE BM25 INDEX")
    print("=" * 70)

    start = time.perf_counter()

    documents = load_documents()

    load_time = time.perf_counter() - start

    print(f"Documents loaded: {len(documents):,}")
    print(f"Loading time: {load_time:.4f} seconds")

    start = time.perf_counter()

    bm25 = BM25(k1=1.5, b=0.75)

    bm25.fit(documents)

    index_time = time.perf_counter() - start

    print(f"Index construction time: {index_time:.4f} seconds")

    print("\nINDEX STATISTICS")
    print("-" * 70)

    for key, value in bm25.statistics().items():

        if isinstance(value, float):
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: {value:,}")

    return bm25


def search_documents(bm25, query, top_k=5):

    print("\nQUERY:", query)
    print("=" * 70)

    start = time.perf_counter()

    results = bm25.search(query, top_k=top_k)

    search_time = time.perf_counter() - start

    print(f"Results returned: {len(results)}")
    print(f"Ranking latency: {search_time * 1000:.2f} ms")

    if not results:

        print("No matching documents found.")

        return

    for rank, result in enumerate(results, start=1):

        document = get_document(
            result["document_id"]
        )

        if document is None:
            continue

        print("\n" + "-" * 70)

        print(f"Rank: {rank}")
        print(f"BM25 score: {result['score']:.4f}")

        print("Document ID:", document["document_id"])
        print("Title:", document["title"])
        print("Source type:", document["source_type"])
        print("Published at:", document["published_at"])
        print("Source URL:", document["source_url"])

        print("\nDocument preview:")

        print(document["text"][:600])


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--query",
        type=str,
        default=None
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=5
    )

    args = parser.parse_args()

    bm25 = build_index()

    if args.query is not None:

        search_documents(
            bm25,
            args.query,
            args.top_k
        )

        return

    print("\nINTERACTIVE SEARCH MODE")
    print("Type 'exit' to quit.")

    while True:

        query = input("\nEnter search query: ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        search_documents(
            bm25,
            query,
            args.top_k
        )


if __name__ == "__main__":

    main()
