

import re
import unicodedata


TOKEN_PATTERN = re.compile(
    r"[a-z0-9]+"
    r"(?:[.\-/][a-z0-9]+)*"
    r"%?"
)


def tokenize(text):

    if not text:
        return []

    # Normalise Unicode characters
    text = unicodedata.normalize("NFKC", text)

    # Normalise common dash variants
    text = text.translate(str.maketrans({
        "–": "-",
        "—": "-",
        "−": "-",
        "‐": "-",
        "‑": "-"
    }))

    # Case-insensitive matching
    text = text.casefold()

    # Extract tokens
    tokens = TOKEN_PATTERN.findall(text)

    return tokens


def tokenizer_demo():

    examples = [

        "Testosterone 12.5mg pellet",

        "Recall number: D-0232-2019",

        "Package NDC: 69761-112-01",

        "Class II drug recall",

        "Sodium Acetate Injection",

        "Nandrolone Decanoate 300 mg/mL",

        "FDA reported a shortage on 12/07/2026.",

        "Lidocaine Hydrochloride 1%",

        "Which drugs were recalled due to contamination?"

    ]

    print("SUPPLYTRACE TOKENIZER")
    print("=" * 70)

    for example in examples:

        print("\nOriginal:", example)

        print("Tokens:", tokenize(example))


import math
from collections import Counter, defaultdict



class BM25:

    def __init__(self, k1=1.5, b=0.75):

        self.k1 = k1
        self.b = b

        self.document_ids = []

        self.document_lengths = {}

        self.inverted_index = defaultdict(dict)

        self.idf = {}

        self.avgdl = 0.0

        self.N = 0

    def fit(self, documents):

        # Reset index before fitting
        self.document_ids = []
        self.document_lengths = {}
        self.inverted_index = defaultdict(dict)
        self.idf = {}
        self.avgdl = 0.0
        self.N = 0

        for document_id, text in documents:

            if document_id in self.document_lengths:

                raise ValueError(
                    f"Duplicate document ID: {document_id}"
                )

            tokens = tokenize(text)

            if not tokens:
                continue

            self.document_ids.append(document_id)

            self.document_lengths[document_id] = len(tokens)

            # Calculate term frequencies
            term_frequencies = Counter(tokens)

            # Build inverted index
            for term, frequency in term_frequencies.items():

                self.inverted_index[term][document_id] = (
                    frequency
                )

        # Total indexed documents
        self.N = len(self.document_ids)

        if self.N == 0:
            return self

        # Average document length
        self.avgdl = (
            sum(self.document_lengths.values()) / self.N
        )

        # Calculate inverse document frequency
        for term, postings in self.inverted_index.items():

            df = len(postings)

            self.idf[term] = math.log(
                1 + (self.N - df + 0.5) / (df + 0.5)
            )

        return self

    def search(self, query, top_k=10):

        if self.N == 0 or top_k <= 0:
            return []

        query_tokens = set(tokenize(query))

        scores = defaultdict(float)

        for term in sorted(query_tokens):

            # Ignore terms not present in the corpus
            if term not in self.inverted_index:
                continue

            idf = self.idf[term]

            postings = self.inverted_index[term]

            for document_id, tf in postings.items():

                document_length = (
                    self.document_lengths[document_id]
                )

                # BM25 numerator
                numerator = tf * (self.k1 + 1)

                # BM25 denominator
                denominator = tf + self.k1 * (
                    1 - self.b
                    + self.b * document_length / self.avgdl
                )

                # Contribution of the current query term
                score = idf * numerator / denominator

                scores[document_id] += score

        # Rank documents by descending relevance
        ranked_results = sorted(
            scores.items(),
            key=lambda item: (-item[1], item[0])
        )

        return [
            {
                "document_id": document_id,
                "score": score
            }
            for document_id, score
            in ranked_results[:top_k]
        ]

    def statistics(self):

        return {
            "total_documents": self.N,
            "vocabulary_size": len(self.inverted_index),
            "average_document_length": self.avgdl,
            "total_tokens": sum(
                self.document_lengths.values()
            ),
            "total_postings": sum(
                len(postings)
                for postings in self.inverted_index.values()
            ),
            "k1": self.k1,
            "b": self.b
        }


import sqlite3
import time
import argparse



import os

DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)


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
