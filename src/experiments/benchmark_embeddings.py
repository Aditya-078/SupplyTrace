import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "retrieval"))

import argparse
import sqlite3
import time

import numpy as np
import torch

from sentence_transformers import SentenceTransformer


DB_PATH = "data/processed/supplytrace.db"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--limit", type=int, default=500)

    parser.add_argument("--batch-size", type=int, default=32)

    args = parser.parse_args()

    if args.limit <= 0 or args.batch_size <= 0:
        raise ValueError("Limit and batch size must be positive")

    print("SUPPLYTRACE EMBEDDING BENCHMARK")
    print("=" * 70)

    device = "cuda" if torch.cuda.is_available() else "cpu"

    print("PyTorch version:", torch.__version__)
    print("CUDA available:", torch.cuda.is_available())
    print("Execution device:", device)
    print("CPU threads:", torch.get_num_threads())

    conn = sqlite3.connect(DB_PATH)

    total_chunks = conn.execute("""
        SELECT COUNT(*) FROM chunks
    """).fetchone()[0]

    rows = conn.execute("""
        SELECT chunk_id, text
        FROM chunks
        ORDER BY chunk_id
        LIMIT ?
    """, (args.limit,)).fetchall()

    conn.close()

    if not rows:
        raise ValueError("No chunks found")

    chunk_ids = [row[0] for row in rows]
    texts = [row[1] for row in rows]

    print("\nDATASET")
    print("=" * 70)

    print("Total corpus chunks:", total_chunks)
    print("Benchmark chunks:", len(texts))
    print("Batch size:", args.batch_size)

    print("\nMODEL LOADING")
    print("=" * 70)

    start = time.perf_counter()

    model = SentenceTransformer(
        MODEL_NAME,
        device=device
    )

    load_time = time.perf_counter() - start

    print("Model:", MODEL_NAME)
    print("Model loading time:", round(load_time, 4), "seconds")
    print("Maximum sequence length:", model.max_seq_length)

    # Warm-up to reduce first-inference overhead
    model.encode(
        texts[:min(8, len(texts))],
        normalize_embeddings=True,
        show_progress_bar=False
    )

    if device == "cuda":
        torch.cuda.synchronize()

    print("\nEMBEDDING GENERATION")
    print("=" * 70)

    start = time.perf_counter()

    embeddings = model.encode(
        texts,
        batch_size=args.batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    if device == "cuda":
        torch.cuda.synchronize()

    elapsed = time.perf_counter() - start

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    print("\nEMBEDDING VALIDATION")
    print("=" * 70)

    expected_shape = (len(texts), 384)

    assert embeddings.shape == expected_shape, (
        f"Unexpected shape: {embeddings.shape}"
    )

    assert np.isfinite(embeddings).all(), (
        "Embeddings contain NaN or infinity"
    )

    norms = np.linalg.norm(
        embeddings,
        axis=1
    )

    assert np.allclose(
        norms,
        1.0,
        atol=1e-5
    ), "Embeddings are not normalised"

    print("Embedding shape:", embeddings.shape)
    print("Data type:", embeddings.dtype)
    print("Minimum vector norm:", round(float(norms.min()), 6))
    print("Maximum vector norm:", round(float(norms.max()), 6))
    print("Invalid numerical values: 0")
    print("Validation status: PASSED")

    throughput = len(texts) / elapsed

    estimated_seconds = total_chunks / throughput

    print("\nPERFORMANCE RESULTS")
    print("=" * 70)

    print("Chunks encoded:", len(texts))

    print(
        "Encoding time:",
        round(elapsed, 4),
        "seconds"
    )

    print(
        "Throughput:",
        round(throughput, 2),
        "chunks/second"
    )

    print(
        "Average encoding time:",
        round(elapsed / len(texts) * 1000, 4),
        "ms/chunk"
    )

    print(
        "Embedding memory:",
        round(embeddings.nbytes / 1024**2, 4),
        "MiB"
    )

    print(
        "Estimated full-corpus encoding time:",
        round(estimated_seconds / 60, 2),
        "minutes"
    )

    print("\nSAMPLE EMBEDDING")
    print("=" * 70)

    print("Chunk ID:", chunk_ids[0])
    print("Text preview:", texts[0][:200])
    print("First 10 dimensions:", embeddings[0][:10])


if __name__ == "__main__":
    main()
