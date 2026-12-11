
import math
from collections import Counter, defaultdict

from tokenizer import tokenize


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
