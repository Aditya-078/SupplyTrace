
import sqlite3

DB_PATH = "data/processed/supplytrace.db"


def main():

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


if __name__ == "__main__":
    main()
