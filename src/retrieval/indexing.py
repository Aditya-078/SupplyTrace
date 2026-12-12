

import sqlite3
import time
from collections import Counter

from transformers import AutoTokenizer
import os

DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 220
CHUNK_OVERLAP = 40


def chunk_document(
    document_id,
    text,
    tokenizer,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):

    if not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk overlap")

    if not text or not text.strip():
        return []

    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
        verbose=False
    )

    offsets = encoded["offset_mapping"]

    chunks = []

    stride = chunk_size - overlap

    for start in range(0, len(offsets), stride):

        end = min(start + chunk_size, len(offsets))

        start_char = offsets[start][0]
        end_char = offsets[end - 1][1]

        chunk_text = text[start_char:end_char]

        chunk_index = len(chunks)

        chunks.append({
            "chunk_id": f"{document_id}_{chunk_index}",
            "document_id": document_id,
            "chunk_index": chunk_index,
            "text": chunk_text,
            "start_char": start_char,
            "end_char": end_char,
            "token_count": end - start
        })

        if end == len(offsets):
            break

    return chunks


def preview_chunks():

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME,
        use_fast=True
    )

    conn = sqlite3.connect(DB_PATH)

    source_types = [
        "drug_recall",
        "drug_shortage",
        "regulatory_report"
    ]

    print("DOCUMENT CHUNKING TEST")
    print("=" * 70)

    start_time = time.perf_counter()

    total_documents = 0
    total_chunks = 0

    source_counts = Counter()

    for source_type in source_types:

        documents = conn.execute("""
            SELECT document_id, title, text
            FROM documents
            WHERE source_type = ?
              AND duplicate_of IS NULL
            ORDER BY document_id
            LIMIT 3
        """, (source_type,)).fetchall()

        for document_id, title, text in documents:

            chunks = chunk_document(
                document_id,
                text,
                tokenizer
            )

            total_documents += 1
            total_chunks += len(chunks)

            source_counts[source_type] += len(chunks)

            print("\n" + "-" * 70)
            print("Document ID:", document_id)
            print("Source type:", source_type)
            print("Title:", title)
            print("Original characters:", len(text))
            print("Chunks generated:", len(chunks))

            for chunk in chunks:

                assert (
                    text[
                        chunk["start_char"]:
                        chunk["end_char"]
                    ] == chunk["text"]
                )

                actual_tokens = len(
                    tokenizer(
                        chunk["text"],
                        add_special_tokens=True,
                        truncation=False
                    )["input_ids"]
                )

                assert actual_tokens <= 256, (
                    "Chunk exceeds model token limit"
                )

            if chunks:

                print(
                    "First chunk tokens:",
                    chunks[0]["token_count"]
                )

                print(
                    "Last chunk tokens:",
                    chunks[-1]["token_count"]
                )

                print(
                    "First chunk preview:",
                    chunks[0]["text"][:250]
                )

    conn.close()

    print("\nFINAL RESULTS")
    print("=" * 70)

    print("Documents processed:", total_documents)
    print("Total chunks:", total_chunks)

    print("\nCHUNKS BY SOURCE")

    for source, count in source_counts.items():
        print(f"{source}: {count}")

    print(
        "\nProcessing time:",
        round(time.perf_counter() - start_time, 4),
        "seconds"
    )


import sqlite3

DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)


def create_chunk_table():

    conn = sqlite3.connect(DB_PATH)

    conn.execute("PRAGMA foreign_keys = ON")

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS chunks (

            chunk_id TEXT PRIMARY KEY,

            document_id TEXT NOT NULL,

            chunk_index INTEGER NOT NULL,

            text TEXT NOT NULL,

            start_char INTEGER NOT NULL,

            end_char INTEGER NOT NULL,

            token_count INTEGER NOT NULL,

            tokenizer_name TEXT NOT NULL,

            chunk_size INTEGER NOT NULL,

            chunk_overlap INTEGER NOT NULL,

            content_hash TEXT NOT NULL,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (document_id)
                REFERENCES documents(document_id)
                ON DELETE CASCADE,

            UNIQUE(document_id, chunk_index),

            CHECK(chunk_index >= 0),

            CHECK(start_char >= 0),

            CHECK(end_char > start_char),

            CHECK(token_count > 0),

            CHECK(token_count <= chunk_size),

            CHECK(chunk_overlap >= 0),

            CHECK(chunk_overlap < chunk_size)

        );

        CREATE INDEX IF NOT EXISTS idx_chunks_document
            ON chunks(document_id);

        CREATE INDEX IF NOT EXISTS idx_chunks_content_hash
            ON chunks(content_hash);

    """)

    conn.commit()

    print("Chunk table created successfully.")

    print("\nTABLE SCHEMA")
    print("=" * 70)

    for row in conn.execute(
        "PRAGMA table_info(chunks)"
    ):
        print(row)

    count = conn.execute(
        "SELECT COUNT(*) FROM chunks"
    ).fetchone()[0]

    print("\nExisting chunks:", count)

    print(
        "Database integrity:",
        conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]
    )

    conn.close()


import argparse
import sqlite3
import time

from collections import Counter
from transformers import AutoTokenizer



DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)


def process_chunks():

    parser = argparse.ArgumentParser()

    parser.add_argument("--all", action="store_true")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--force", action="store_true")

    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_NAME,
        use_fast=True
    )

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    query = """
        SELECT
            document_id,
            source_type,
            text,
            content_hash
        FROM documents
        WHERE duplicate_of IS NULL
          AND text IS NOT NULL
          AND TRIM(text) != ''
        ORDER BY document_id
    """

    if args.all:
        documents = conn.execute(query).fetchall()
    else:
        documents = conn.execute(
            query + " LIMIT ?",
            (args.limit,)
        ).fetchall()

    # Remove chunks belonging to documents
    # that are no longer eligible for indexing.

    conn.execute("""
        DELETE FROM chunks
        WHERE document_id NOT IN (
            SELECT document_id
            FROM documents
            WHERE duplicate_of IS NULL
              AND text IS NOT NULL
              AND TRIM(text) != ''
        )
    """)

    conn.commit()

    print("SUPPLYTRACE CHUNK PROCESSING")
    print("=" * 70)

    print("Documents selected:", len(documents))
    print("Tokenizer:", MODEL_NAME)
    print("Chunk size:", CHUNK_SIZE)
    print("Chunk overlap:", CHUNK_OVERLAP)
    print("Force rebuild:", args.force)

    start_time = time.perf_counter()

    processed = 0
    skipped = 0
    generated = 0

    source_counts = Counter()

    try:

        for i, document in enumerate(documents, 1):

            document_id, source_type, text, content_hash = document

            existing = conn.execute("""
                SELECT
                    COUNT(*),
                    SUM(
                        CASE WHEN content_hash = ?
                          AND tokenizer_name = ?
                          AND chunk_size = ?
                          AND chunk_overlap = ?
                        THEN 1 ELSE 0 END
                    )
                FROM chunks
                WHERE document_id = ?
            """, (
                content_hash,
                MODEL_NAME,
                CHUNK_SIZE,
                CHUNK_OVERLAP,
                document_id
            )).fetchone()

            existing_count, matching_count = existing

            if (
                not args.force
                and existing_count > 0
                and existing_count == matching_count
            ):

                skipped += 1

            else:

                chunks = chunk_document(
                    document_id,
                    text,
                    tokenizer
                )

                if not chunks:
                    raise ValueError(
                        f"No chunks for {document_id}"
                    )

                rows = []

                for chunk in chunks:

                    assert (
                        text[
                            chunk["start_char"]:
                            chunk["end_char"]
                        ] == chunk["text"]
                    )

                    actual_tokens = len(
                        tokenizer(
                            chunk["text"],
                            add_special_tokens=True,
                            truncation=False,
                            verbose=False
                        )["input_ids"]
                    )

                    assert actual_tokens <= 256, (
                        f"Token limit exceeded: "
                        f"{chunk['chunk_id']}"
                    )

                    rows.append((
                        chunk["chunk_id"],
                        document_id,
                        chunk["chunk_index"],
                        chunk["text"],
                        chunk["start_char"],
                        chunk["end_char"],
                        chunk["token_count"],
                        MODEL_NAME,
                        CHUNK_SIZE,
                        CHUNK_OVERLAP,
                        content_hash
                    ))

                conn.execute("""
                    DELETE FROM chunks
                    WHERE document_id = ?
                """, (document_id,))

                conn.executemany("""
                    INSERT INTO chunks (
                        chunk_id,
                        document_id,
                        chunk_index,
                        text,
                        start_char,
                        end_char,
                        token_count,
                        tokenizer_name,
                        chunk_size,
                        chunk_overlap,
                        content_hash
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, rows)

                processed += 1
                generated += len(rows)

                source_counts[source_type] += len(rows)

            if i % 500 == 0:

                conn.commit()

                elapsed = time.perf_counter() - start_time

                print(
                    f"Progress: {i:,}/{len(documents):,} | "
                    f"Generated: {generated:,} | "
                    f"Skipped: {skipped:,} | "
                    f"Elapsed: {elapsed:.2f}s"
                )

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        elapsed = time.perf_counter() - start_time

        total_chunks = conn.execute("""
            SELECT COUNT(*) FROM chunks
        """).fetchone()[0]

        conn.close()

    print("\nFINAL RESULTS")
    print("=" * 70)

    print(f"Documents selected: {len(documents):,}")
    print(f"Documents processed: {processed:,}")
    print(f"Documents skipped: {skipped:,}")
    print(f"New chunks generated: {generated:,}")
    print(f"Total stored chunks: {total_chunks:,}")

    print("\nNEW CHUNKS BY SOURCE")

    for source, count in source_counts.items():
        print(f"{source}: {count:,}")

    print(f"\nTotal processing time: {elapsed:.2f}s")

    if documents:
        print(
            "Average time per selected document:",
            f"{elapsed / len(documents):.4f}s"
        )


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


DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)

OUTPUT_DIR = Path(
    os.environ.get(
        "SUPPLYTRACE_EMBEDDINGS",
        "data/processed/embeddings"
    )
)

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


def generate_embeddings():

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
    import sys
    commands = {"preview": preview_chunks, "setup": create_chunk_table,
                "chunks": process_chunks, "embeddings": generate_embeddings}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print("Usage: indexing.py {preview|setup|chunks|embeddings} [options]")
        sys.exit(1)
    command = sys.argv.pop(1)
    commands[command]()
