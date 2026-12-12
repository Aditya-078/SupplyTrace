import argparse
import time
from collections import defaultdict

from search_bm25 import build_index, get_document
from search_semantic import SemanticSearch


def reciprocal_rank_fusion(rankings, k=60):

    scores = defaultdict(float)

    for results in rankings:
        for rank, result in enumerate(results, start=1):

            document_id = result["document_id"]

            scores[document_id] += 1 / (k + rank)

    return sorted(
        scores.items(),
        key=lambda item: (-item[1], item[0])
    )


class HybridSearch:

    def __init__(self):

        self.bm25 = build_index()
        self.semantic = SemanticSearch()

    def search(self, query, top_k=5, depth=20):

        if not query.strip():
            return []

        if top_k <= 0 or depth < top_k:
            raise ValueError("Invalid retrieval depth")

        # Lexical retrieval
        lexical = self.bm25.search(
            query,
            top_k=depth
        )

        # Semantic retrieval
        semantic, _ = self.semantic.search(
            query,
            top_k=depth,
            level="document"
        )

        # Combine rankings
        fused = reciprocal_rank_fusion(
            [lexical, semantic]
        )

        lexical_ranks = {
            r["document_id"]: i
            for i, r in enumerate(lexical, 1)
        }

        semantic_ranks = {
            r["document_id"]: i
            for i, r in enumerate(semantic, 1)
        }

        results = []

        for document_id, score in fused[:top_k]:

            document = dict(get_document(document_id))

            document["rrf_score"] = score

            document["bm25_rank"] = lexical_ranks.get(
                document_id
            )

            document["semantic_rank"] = semantic_ranks.get(
                document_id
            )

            results.append(document)

        return results


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--top-k", type=int, default=3)

    args = parser.parse_args()

    engine = HybridSearch()

    print("\nHYBRID SEARCH READY")
    print("Type 'exit' to quit.")

    while True:

        query = input("\nQuery: ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        start = time.perf_counter()

        results = engine.search(
            query,
            top_k=args.top_k
        )

        elapsed = (time.perf_counter() - start) * 1000

        print(f"\nSearch time: {elapsed:.2f} ms")

        for rank, result in enumerate(results, 1):

            print("\n" + "-" * 60)

            print("Rank:", rank)
            print("Document ID:", result["document_id"])
            print("Title:", result["title"])
            print("Source:", result["source_type"])
            print("RRF score:", round(result["rrf_score"], 6))
            print("BM25 rank:", result["bm25_rank"])
            print("Semantic rank:", result["semantic_rank"])
            print("Source URL:", result["source_url"])
            print("Evidence:", result["text"][:600])


if __name__ == "__main__":
    main()