
import sqlite3
import os

DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)


with sqlite3.connect(DB_PATH) as conn:

    conn.execute("PRAGMA foreign_keys = ON")

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS relationships (

            relationship_id INTEGER PRIMARY KEY AUTOINCREMENT,

            document_id TEXT NOT NULL,

            subject_text TEXT NOT NULL,
            subject_type TEXT NOT NULL,
            subject_normalized TEXT NOT NULL,

            predicate TEXT NOT NULL,

            object_text TEXT NOT NULL,
            object_type TEXT NOT NULL,
            object_normalized TEXT NOT NULL,

            evidence_text TEXT NOT NULL,
            evidence_start INTEGER,
            evidence_end INTEGER,
            evidence_field TEXT,

            extraction_method TEXT NOT NULL,

            extracted_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (document_id)
                REFERENCES documents(document_id)
                ON DELETE CASCADE,

            UNIQUE (
                document_id,
                subject_normalized,
                subject_type,
                predicate,
                object_normalized,
                object_type,
                extraction_method
            )
        );

        CREATE INDEX IF NOT EXISTS idx_rel_document
        ON relationships(document_id);

        CREATE INDEX IF NOT EXISTS idx_rel_subject
        ON relationships(subject_normalized);

        CREATE INDEX IF NOT EXISTS idx_rel_object
        ON relationships(object_normalized);

        CREATE INDEX IF NOT EXISTS idx_rel_predicate
        ON relationships(predicate);

        CREATE INDEX IF NOT EXISTS idx_rel_subject_predicate
        ON relationships(subject_normalized, predicate);

        CREATE INDEX IF NOT EXISTS idx_rel_object_predicate
        ON relationships(object_normalized, predicate);
    """)

    print("Relationships table created successfully.")

    print("\nDATABASE TABLES:")

    tables = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name
    """).fetchall()

    for table in tables:
        print(" -", table[0])
