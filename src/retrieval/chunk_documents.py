
import sqlite3
import time
from collections import Counter

from transformers import AutoTokenizer


DB_PATH = "data/processed/supplytrace.db"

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


def main():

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


if __name__ == "__main__":
    main()
