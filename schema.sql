
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    source_id TEXT,
    source_name TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_url TEXT,
    jurisdiction TEXT,
    file_path TEXT NOT NULL,
    file_format TEXT NOT NULL,
    title TEXT,
    text TEXT NOT NULL,
    published_at TEXT,
    retrieved_at TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    duplicate_of TEXT,
    metadata_json TEXT NOT NULL,
    ingestion_version TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_documents_source_type
ON documents(source_type);

CREATE INDEX IF NOT EXISTS idx_documents_content_hash
ON documents(content_hash);

CREATE INDEX IF NOT EXISTS idx_documents_source_id
ON documents(source_id);
