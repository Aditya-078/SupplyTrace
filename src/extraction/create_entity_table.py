
import sqlite3
import os
DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)

with sqlite3.connect(DB_PATH) as conn:

    conn.execute("PRAGMA foreign_keys = ON")

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS entities (
            entity_id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id TEXT NOT NULL,
            entity_text TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            normalized_text TEXT NOT NULL,
            start_char INTEGER NOT NULL,
            end_char INTEGER NOT NULL,
            extraction_method TEXT NOT NULL,
            extracted_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (document_id)
                REFERENCES documents(document_id)
                ON DELETE CASCADE,

            UNIQUE (
                document_id,
                start_char,
                end_char,
                entity_type
            )
        );

        CREATE INDEX IF NOT EXISTS idx_entities_document
        ON entities(document_id);

        CREATE INDEX IF NOT EXISTS idx_entities_type
        ON entities(entity_type);

        CREATE INDEX IF NOT EXISTS idx_entities_normalized
        ON entities(normalized_text);
    """)

    print("Entities table created successfully.")

    print("\nDATABASE TABLES:")

    tables = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name
    """).fetchall()

    for table in tables:
        print(" -", table[0])
