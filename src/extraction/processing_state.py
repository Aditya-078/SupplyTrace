
def init_processing_state(conn):

    conn.execute("""
        CREATE TABLE IF NOT EXISTS processing_state (
            document_id TEXT NOT NULL,
            stage TEXT NOT NULL,
            content_hash TEXT NOT NULL,
            processed_at TEXT DEFAULT CURRENT_TIMESTAMP,

            PRIMARY KEY (document_id, stage),

            FOREIGN KEY (document_id)
                REFERENCES documents(document_id)
                ON DELETE CASCADE
        )
    """)


def needs_processing(conn, document_id, stage, content_hash):

    row = conn.execute("""
        SELECT content_hash
        FROM processing_state
        WHERE document_id = ?
          AND stage = ?
    """, (document_id, stage)).fetchone()

    return row is None or row[0] != content_hash


def mark_processed(conn, document_id, stage, content_hash):

    conn.execute("""
        INSERT INTO processing_state (
            document_id,
            stage,
            content_hash
        )
        VALUES (?, ?, ?)

        ON CONFLICT(document_id, stage)
        DO UPDATE SET
            content_hash = excluded.content_hash,
            processed_at = CURRENT_TIMESTAMP
    """, (document_id, stage, content_hash))
