
import argparse
import hashlib
import json
import sqlite3
import time

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

from sentence_transformers import SentenceTransformer


DB_PATH = "data/processed/supplytrace.db"

OUTPUT_DIR = Path("data/processed/embeddings")

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

DIMENSIONS = 384

DEFAULT_BATCH_SIZE = 16


def text_hash(text):

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def file_hash(path):

    digest = hashlib.sha256()

    with open(path, "rb") as f:

        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def load_chunks():

    conn = sqlite3.connect(DB_PATH)

    rows = conn.execute("""
        SELECT chunk_id, text
        FROM chunks
        ORDER BY chunk_id
    """).fetchall()

    conn.close()

    return rows


def validate_embeddings(embeddings, expected_count):

    expected_shape = (
        expected_count,
        DIMENSIONS
    )

    if embeddings.shape != expected_shape:
        raise ValueError(
            f"Invalid embedding shape: {embeddings.shape}"
        )

    if embeddings.dtype != np.float32:
        raise ValueError("Invalid embedding data type")

    if not np.isfinite(embeddings).all():
        raise ValueError("NaN or infinity detected")

    norms = np.linalg.norm(
        embeddings,
        axis=1
    )

    if not np.allclose(norms, 1.0, atol=1e-5):
        raise ValueError("Embedding normalisation failed")


def load_existing_embeddings(model_config):

    vector_path = OUTPUT_DIR / "embeddings.npy"

    ids_path = OUTPUT_DIR / "chunk_ids.json"

    manifest_path = OUTPUT_DIR / "manifest.json"

    if not all(
        p.exists()
        for p in [vector_path, ids_path, manifest_path]
    ):
        return {}

    try:

        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)

        if manifest["model_config"] != model_config:

            print("Model configuration changed.")
            print("Existing embeddings will not be reused.")

            return {}

        if file_hash(vector_path) != manifest["vector_hash"]:
            raise ValueError("Vector file checksum mismatch")

        if file_hash(ids_path) != manifest["ids_hash"]:
            raise ValueError("Chunk ID file checksum mismatch")

        with open(ids_path, encoding="utf-8") as f:
            chunk_ids = json.load(f)

        embeddings = np.load(
            vector_path,
            allow_pickle=False
        )

        validate_embeddings(
            embeddings,
            len(chunk_ids)
        )

        hashes = manifest["chunk_hashes"]

        if len(set(chunk_ids)) != len(chunk_ids):
            raise ValueError("Duplicate chunk IDs")

        return {
            chunk_id: (
                hashes[chunk_id],
                embeddings[i]
            )
            for i, chunk_id in enumerate(chunk_ids)
        }

    except (ValueError, KeyError, OSError, TypeError) as error:

        print("Existing cache invalid:", error)
        print("Embeddings will be regenerated.")

        return {}


def save_embeddings(
    embeddings,
    chunk_ids,
    chunk_hashes,
    model_config
):

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    vector_path = OUTPUT_DIR / "embeddings.npy"

    ids_path = OUTPUT_DIR / "chunk_ids.json"

    manifest_path = OUTPUT_DIR / "manifest.json"

    vector_temp = OUTPUT_DIR / "embeddings.tmp.npy"

    ids_temp = OUTPUT_DIR / "chunk_ids.tmp.json"

    manifest_temp = OUTPUT_DIR / "manifest.tmp.json"

    np.save(
        vector_temp,
        embeddings,
        allow_pickle=False
    )

    with open(ids_temp, "w", encoding="utf-8") as f:

        json.dump(
            chunk_ids,
            f,
            indent=2
        )

    manifest = {

        "model_config": model_config,

        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "total_embeddings": len(chunk_ids),

        "embedding_shape": list(embeddings.shape),

        "chunk_hashes": chunk_hashes,

        "vector_hash": file_hash(vector_temp),

        "ids_hash": file_hash(ids_temp)
    }

    with open(manifest_temp, "w", encoding="utf-8") as f:

        json.dump(
            manifest,
            f,
            indent=2
        )

    vector_temp.replace(vector_path)

    ids_temp.replace(ids_path)

    manifest_temp.replace(manifest_path)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE
    )

    parser.add_argument(
        "--force",
        action="store_true"
    )

    args = parser.parse_args()

    if args.batch_size <= 0:
        raise ValueError("Batch size must be positive")

    total_start = time.perf_counter()

    print("SUPPLYTRACE EMBEDDING GENERATION")
    print("=" * 70)

    rows = load_chunks()

    if not rows:
        raise ValueError("No chunks found")

    chunk_ids = [
        row[0] for row in rows
    ]

    chunk_hashes = {
        chunk_id: text_hash(text)
        for chunk_id, text in rows
    }

    device = (
        "cuda"
        if torch.cuda.is_available()
        else "cpu"
    )

    print("Total chunks:", len(rows))
    print("Device:", device)
    print("Batch size:", args.batch_size)
    print("CPU threads:", torch.get_num_threads())

    model = SentenceTransformer(
        MODEL_NAME,
        device=device
    )

    # Record the resolved model revision when available.
    revision = getattr(
        model[0].auto_model.config,
        "_commit_hash",
        None
    )

    model_config = {
        "model_name": MODEL_NAME,
        "model_revision": revision,
        "dimensions": DIMENSIONS,
        "max_sequence_length": model.max_seq_length,
        "dtype": "float32",
        "normalised": True
    }

    print("Model revision:", revision)

    existing = (
        {}
        if args.force
        else load_existing_embeddings(model_config)
    )

    embeddings = np.empty(
        (len(rows), DIMENSIONS),
        dtype=np.float32
    )

    pending_indices = []

    pending_texts = []

    reused = 0

    for i, (chunk_id, text) in enumerate(rows):

        cached = existing.get(chunk_id)

        if (
            cached is not None
            and cached[0] == chunk_hashes[chunk_id]
        ):

            embeddings[i] = cached[1]

            reused += 1

        else:

            pending_indices.append(i)

            pending_texts.append(text)

    print("\nINCREMENTAL PROCESSING")
    print("=" * 70)

    print("Reusable embeddings:", reused)

    print(
        "New or changed chunks:",
        len(pending_texts)
    )

    encoding_time = 0.0

    if pending_texts:

        print("\nENCODING CHUNKS")
        print("=" * 70)

        start = time.perf_counter()

        new_embeddings = model.encode(
            pending_texts,
            batch_size=args.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=True
        )

        if device == "cuda":
            torch.cuda.synchronize()

        encoding_time = time.perf_counter() - start

        new_embeddings = np.asarray(
            new_embeddings,
            dtype=np.float32
        )

        validate_embeddings(
            new_embeddings,
            len(pending_texts)
        )

        embeddings[pending_indices] = new_embeddings

    print("\nVALIDATING COMPLETE MATRIX")
    print("=" * 70)

    validate_embeddings(
        embeddings,
        len(rows)
    )

    print("Embedding shape:", embeddings.shape)

    print("Data type:", embeddings.dtype)

    print("Validation status: PASSED")

    print("\nSAVING EMBEDDINGS")
    print("=" * 70)

    save_embeddings(
        embeddings,
        chunk_ids,
        chunk_hashes,
        model_config
    )

    print("Saved to:", OUTPUT_DIR)

    print("\nFINAL RESULTS")
    print("=" * 70)

    print("Total embeddings:", len(embeddings))

    print("Reused embeddings:", reused)

    print("New embeddings:", len(pending_texts))

    print(
        "Matrix memory:",
        round(embeddings.nbytes / 1024**2, 2),
        "MiB"
    )

    print(
        "Encoding time:",
        round(encoding_time, 2),
        "seconds"
    )

    if encoding_time > 0:

        print(
            "Encoding throughput:",
            round(
                len(pending_texts) / encoding_time,
                2
            ),
            "chunks/second"
        )

    print(
        "Total runtime:",
        round(time.perf_counter() - total_start, 2),
        "seconds"
    )


if __name__ == "__main__":
    main()
