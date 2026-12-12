
import argparse
import json
import sqlite3
import time

import numpy as np
import torch

from sentence_transformers import SentenceTransformer

from generate_embeddings import (
    DB_PATH,
    OUTPUT_DIR,
    MODEL_NAME,
    file_hash,
    text_hash,
    validate_embeddings
)


class SemanticSearch:

    def __init__(self):

        start = time.perf_counter()

        print("LOADING SEMANTIC INDEX")
        print("=" * 70)

        vector_path = OUTPUT_DIR / "embeddings.npy"
        ids_path = OUTPUT_DIR / "chunk_ids.json"
        manifest_path = OUTPUT_DIR / "manifest.json"

        # Load the embedding manifest.

        with open(manifest_path, encoding="utf-8") as f:
            self.manifest = json.load(f)

        # Verify file integrity.

        if file_hash(vector_path) != self.manifest["vector_hash"]:
            raise ValueError("Vector file checksum mismatch")

        if file_hash(ids_path) != self.manifest["ids_hash"]:
            raise ValueError("Chunk ID checksum mismatch")

        # Load chunk IDs.

        with open(ids_path, encoding="utf-8") as f:
            self.chunk_ids = json.load(f)

        # Load embedding matrix.

        self.embeddings = np.load(
            vector_path,
            allow_pickle=False
        )

        validate_embeddings(
            self.embeddings,
            len(self.chunk_ids)
        )

        if len(set(self.chunk_ids)) != len(self.chunk_ids):
            raise ValueError("Duplicate chunk IDs")

        # Verify that stored embeddings match current chunks.

        with sqlite3.connect(DB_PATH) as conn:

            rows = conn.execute("""
                SELECT
                    chunk_id,
                    document_id,
                    text
                FROM chunks
                ORDER BY chunk_id
            """).fetchall()

        current_ids = [row[0] for row in rows]

        if current_ids != self.chunk_ids:
            raise ValueError(
                "Chunk IDs changed. Regenerate embeddings."
            )

        current_hashes = {
            chunk_id: text_hash(text)
            for chunk_id, document_id, text in rows
        }

        if current_hashes != self.manifest["chunk_hashes"]:
            raise ValueError(
                "Chunk content changed. Regenerate embeddings."
            )

        # Explicit mapping between chunks and parent documents.

        self.chunk_to_document = {
            chunk_id: document_id
            for chunk_id, document_id, text in rows
        }

        self.total_documents = len(
            set(self.chunk_to_document.values())
        )

        print("Total indexed chunks:", len(self.chunk_ids))
        print("Total indexed documents:", self.total_documents)
        print("Embedding shape:", self.embeddings.shape)
        print("Index validation: PASSED")

        # Select available computational device.

        self.device = (
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        )

        # Load the same model used for document embeddings.

        self.model = SentenceTransformer(
            MODEL_NAME,
            device=self.device
        )

        revision = getattr(
            self.model[0].auto_model.config,
            "_commit_hash",
            None
        )

        model_config = {
            "model_name": MODEL_NAME,
            "model_revision": revision,
            "dimensions": 384,
            "max_sequence_length": self.model.max_seq_length,
            "dtype": "float32",
            "normalised": True
        }

        if model_config != self.manifest["model_config"]:
            raise ValueError(
                "Model configuration mismatch. "
                "Regenerate embeddings."
            )

        print("Model:", MODEL_NAME)
        print("Device:", self.device)
        print("Model revision:", revision)

        if revision is None:
            print(
                "Warning: Exact model revision is not pinned."
            )

        print(
            "Initialisation time:",
            round(time.perf_counter() - start, 4),
            "seconds"
        )

    def rank_chunks(self, scores, top_k):

        """
        Return the top-K individual chunks.
        """

        ranked_indices = np.argsort(
            -scores,
            kind="stable"
        )

        return ranked_indices[:top_k]

    def rank_documents(self, scores, top_k):

        """
        Rank unique documents using Maximum Passage
        Score (MaxP) aggregation.

        Each document receives the similarity score
        of its highest-ranked chunk.
        """

        all_ranked_indices = np.argsort(
            -scores,
            kind="stable"
        )

        ranked_indices = []
        seen_documents = set()

        for index in all_ranked_indices:

            chunk_id = self.chunk_ids[index]

            document_id = self.chunk_to_document[chunk_id]

            # Skip documents already represented by
            # a higher-scoring chunk.

            if document_id in seen_documents:
                continue

            seen_documents.add(document_id)

            ranked_indices.append(index)

            if len(ranked_indices) >= top_k:
                break

        return ranked_indices

    def search(self, query, top_k=5, level="chunk"):

        """
        Perform semantic retrieval.

        Parameters
        ----------
        query : str
            User search query.

        top_k : int
            Maximum number of returned results.

        level : str
            'chunk' for passage-level retrieval.
            'document' for document-level retrieval.

        Returns
        -------
        results : list
            Ranked evidence results.

        timings : dict
            Runtime measurements in milliseconds.
        """

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        if level not in ("chunk", "document"):
            raise ValueError("Invalid retrieval level")

        if not query.strip():
            return [], {}

        total_start = time.perf_counter()

        # Step 1: Encode the user query.

        start = time.perf_counter()

        query_embedding = self.model.encode(
            query,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False
        )

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32
        )

        validate_embeddings(
            query_embedding.reshape(1, -1),
            1
        )

        encoding_time = time.perf_counter() - start

        # Step 2: Calculate cosine similarity.
        # All embeddings are L2-normalised.

        start = time.perf_counter()

        scores = self.embeddings @ query_embedding

        similarity_time = time.perf_counter() - start

        # Step 3: Rank chunks or unique documents.

        start = time.perf_counter()

        if level == "chunk":

            ranked_indices = self.rank_chunks(
                scores,
                top_k
            )

        else:

            ranked_indices = self.rank_documents(
                scores,
                top_k
            )

        sorting_time = time.perf_counter() - start

        # Step 4: Retrieve original evidence from SQLite.

        start = time.perf_counter()

        results = []

        with sqlite3.connect(DB_PATH) as conn:

            conn.row_factory = sqlite3.Row

            for index in ranked_indices:

                chunk_id = self.chunk_ids[index]

                row = conn.execute("""
                    SELECT
                        c.chunk_id,
                        c.document_id,
                        c.chunk_index,
                        c.text,
                        c.start_char,
                        c.end_char,
                        d.title,
                        d.source_type,
                        d.source_url,
                        d.published_at
                    FROM chunks c
                    JOIN documents d
                        ON c.document_id = d.document_id
                    WHERE c.chunk_id = ?
                """, (chunk_id,)).fetchone()

                if row is None:
                    raise ValueError(
                        f"Missing chunk: {chunk_id}"
                    )

                result = dict(row)

                result["score"] = float(scores[index])

                results.append(result)

        evidence_time = time.perf_counter() - start

        # Step 5: Validate document-level uniqueness.

        if level == "document":

            document_ids = [
                result["document_id"]
                for result in results
            ]

            if len(document_ids) != len(set(document_ids)):
                raise ValueError(
                    "Duplicate documents in document-level results"
                )

        # Step 6: Record performance measurements.

        timings = {
            "query_encoding_ms": encoding_time * 1000,

            "similarity_ms": similarity_time * 1000,

            "sorting_ms": sorting_time * 1000,

            "ranking_ms": (
                similarity_time + sorting_time
            ) * 1000,

            "evidence_lookup_ms": evidence_time * 1000,

            "total_ms": (
                time.perf_counter() - total_start
            ) * 1000
        }

        return results, timings


def print_results(results, timings, level):

    print("\nSEMANTIC SEARCH RESULTS")
    print("=" * 70)

    unique_documents = len({
        result["document_id"]
        for result in results
    })

    print("Retrieval level:", level)
    print("Returned results:", len(results))
    print("Unique documents:", unique_documents)

    if level == "document":
        print("Aggregation method: MaxP")

    print("\nPERFORMANCE")
    print("-" * 70)

    for name, value in timings.items():

        print(f"{name}: {value:.2f} ms")

    if not results:

        print("\nNo results returned.")

        return

    for rank, result in enumerate(results, start=1):

        print("\n" + "-" * 70)

        print("Rank:", rank)

        print(
            "Cosine similarity:",
            round(result["score"], 4)
        )

        print("Chunk ID:", result["chunk_id"])
        print("Chunk index:", result["chunk_index"])
        print("Document ID:", result["document_id"])
        print("Title:", result["title"])
        print("Source type:", result["source_type"])
        print("Published at:", result["published_at"])
        print("Source URL:", result["source_url"])

        print(
            "Evidence offsets:",
            result["start_char"],
            result["end_char"]
        )

        print("\nEvidence:")
        print(result["text"])


def main():

    parser = argparse.ArgumentParser(
        description="SupplyTrace Semantic Retrieval Engine"
    )

    parser.add_argument(
        "--query",
        type=str,
        help="Search query"
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Maximum number of results"
    )

    parser.add_argument(
        "--level",
        choices=["chunk", "document"],
        default="chunk",
        help="Retrieval granularity"
    )

    args = parser.parse_args()

    if args.top_k <= 0:
        parser.error("--top-k must be positive")

    engine = SemanticSearch()

    # Single-query mode.

    if args.query is not None:

        results, timings = engine.search(
            args.query,
            args.top_k,
            level=args.level
        )

        print_results(
            results,
            timings,
            args.level
        )

        return

    # Interactive search mode.

    print("\nInteractive semantic search")
    print("Retrieval level:", args.level)
    print("Top-K:", args.top_k)
    print("Type 'exit' to quit.")

    while True:

        query = input("\nQuery: ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        results, timings = engine.search(
            query,
            args.top_k,
            level=args.level
        )

        print_results(
            results,
            timings,
            args.level
        )


if __name__ == "__main__":
    main()
