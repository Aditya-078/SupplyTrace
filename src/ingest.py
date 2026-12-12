"""Simple, incremental multi-format ingestion for SupplyTrace.

Supported: PDF, HTML, CSV, JSON, TXT.
Each CSV row / JSON record becomes one document. PDF/HTML/TXT files become one.
Exact duplicates are retained with duplicate_of provenance rather than discarded.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from classification.classifier import classify_document

INGESTION_VERSION = "0.1.0"
SUPPORTED = {".pdf", ".html", ".htm", ".csv", ".json", ".txt"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

def normalize_date(value: str | None) -> str | None:

    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    for fmt in ("%Y%m%d", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(
                value, fmt
            ).strftime("%Y-%m-%d")
        except ValueError:
            continue

    print(f"Warning: Unsupported publication date: {value}")

    return None


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", errors="replace")).hexdigest()


def clean_text(value: str) -> str:
    return " ".join(str(value or "").replace("\x00", " ").split())


def flatten(value: Any, prefix: str = "") -> list[str]:
    """Turn nested JSON values into readable key: value text."""
    parts: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            parts.extend(flatten(child, f"{prefix}{key}."))
    elif isinstance(value, list):
        for child in value:
            parts.extend(flatten(child, prefix))
    elif value is not None and str(value).strip():
        key = prefix[:-1] if prefix.endswith(".") else prefix
        parts.append(f"{key}: {value}" if key else str(value))
    return parts


def read_pdf(path: Path) -> tuple[str, str]:
    import fitz

    with fitz.open(path) as pdf:
        text = "\n".join(page.get_text("text") for page in pdf)
    return path.stem, clean_text(text)


def read_html(path: Path) -> tuple[str, str]:
    from bs4 import BeautifulSoup

    html = path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else path.stem
    return title, clean_text(soup.get_text(" ", strip=True))


def make_document(
    *,
    path: Path,
    source_name: str,
    source_type: str,
    source_url: str | None,
    jurisdiction: str | None,
    title: str,
    text: str,
    source_id: str | None = None,
    published_at: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    text = clean_text(text)
    if not text:
        return None
    
    metadata = dict(metadata or {})
    
    if source_type == "auto":
        classification = classify_document(text)
    
        source_type = classification["source_type"]
    
        metadata["classification"] = classification
    else:
        metadata["classification"] = {
            "source_type": source_type,
            "method": "manual",
            "confidence": None
        }
    
    content_hash = sha256_text(text)
    stable_key = source_id or f"{path.as_posix()}::{content_hash}"
    document_id = sha256_text(f"{source_name}::{stable_key}")[:24]

    return {
        "document_id": document_id,
        "source_id": source_id,
        "source_name": source_name,
        "source_type": source_type,
        "source_url": source_url,
        "jurisdiction": jurisdiction,
        "file_path": str(path),
        "file_format": path.suffix.lower().lstrip("."),
        "title": title,
        "text": text,
        "published_at": normalize_date(published_at),
        "retrieved_at": utc_now(),
        "content_hash": content_hash,
        "metadata_json": json.dumps(metadata or {}, ensure_ascii=False, default=str),
        "ingestion_version": INGESTION_VERSION,
    }


def records_from_json(data: Any) -> list[dict[str, Any]]:
    """Support openFDA's {meta: ..., results: [...]} and ordinary JSON arrays."""
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        for key in ("results", "records", "data", "items"):
            if isinstance(data.get(key), list):
                return [item for item in data[key] if isinstance(item, dict)]
        return [data]
    return []


def ingest_file(path: Path, args: argparse.Namespace) -> Iterable[dict[str, Any]]:
    suffix = path.suffix.lower()
    common = {
        "path": path,
        "source_name": args.source_name,
        "source_type": args.source_type,
        "source_url": args.source_url,
        "jurisdiction": args.jurisdiction,
    }

    if suffix == ".pdf":
        title, text = read_pdf(path)
        doc = make_document(**common, title=title, text=text)
        if doc:
            yield doc

    elif suffix in {".html", ".htm"}:
        title, text = read_html(path)
        doc = make_document(**common, title=title, text=text)
        if doc:
            yield doc

    elif suffix == ".txt":
        text = path.read_text(encoding="utf-8", errors="replace")
        doc = make_document(**common, title=path.stem, text=text)
        if doc:
            yield doc

    elif suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            for index, row in enumerate(reader):
                text = "\n".join(flatten(row))
                source_id = next(
                    (
                        str(row[key])
                        for key in ("id", "report_id", "product_ndc", "ndc", "shortage_id")
                        if row.get(key)
                    ),
                    None,
                )
                published = next(
                    (
                        str(row[key])
                        for key in ("report_date", "effective_time", "published_at", "date")
                        if row.get(key)
                    ),
                    None,
                )
                doc = make_document(
                    **common,
                    title=(row.get("title") or row.get("product_name") or f"{path.stem} row {index + 1}"),
                    text=text,
                    source_id=source_id,
                    published_at=published,
                    metadata={"row_number": index + 2, "original_record": row},
                )
                if doc:
                    yield doc

    elif suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        records = records_from_json(data)

        # FDA Drug Shortages: source-specific mapping.
        if args.source_type == "drug_shortage":
            for index, record in enumerate(records):
                openfda = record.get("openfda") or {}
                fields = {
                    "Generic name": record.get("generic_name"),
                    "Package NDC": record.get("package_ndc"),
                    "Presentation": record.get("presentation"),
                    "Dosage form": record.get("dosage_form"),
                    "Status": record.get("status"),
                    "Resolved note": record.get("resolved_note"),
                    "Company name": record.get("company_name"),
                    "Therapeutic category": record.get("therapeutic_category"),
                    "Initial posting date": record.get("initial_posting_date"),
                    "Change date": record.get("change_date"),
                    "Update date": record.get("update_date"),
                    "Update type": record.get("update_type"),
                    "OpenFDA brand name": openfda.get("brand_name"),
                    "OpenFDA manufacturer name": openfda.get("manufacturer_name"),
                    "OpenFDA product NDC": openfda.get("product_ndc"),
                    "OpenFDA product type": openfda.get("product_type"),
                    "OpenFDA route": openfda.get("route"),
                    "OpenFDA substance name": openfda.get("substance_name"),
                    "OpenFDA application number": openfda.get("application_number"),
                }
                text = "\n".join(
                    f"{key}: {value}"
                    for key, value in fields.items()
                    if value is not None and value != []
                )

                # The record position keeps repeated source combinations distinct
                # within this downloaded FDA snapshot.
                source_id = "|".join(
                    [
                        str(record.get("package_ndc", "")),
                        str(record.get("generic_name", "")),
                        str(record.get("update_date", "")),
                        str(record.get("update_type", "")),
                        f"record_{index}",
                    ]
                )
                title = (
                    record.get("presentation")
                    or record.get("generic_name")
                    or f"FDA shortage record {index + 1}"
                )
                published_at = record.get("update_date") or record.get("change_date")

                doc = make_document(
                    **common,
                    title=str(title),
                    text=text,
                    source_id=source_id,
                    published_at=published_at,
                    metadata={"record_number": index + 1, "original_record": record},
                )
                if doc:
                    yield doc

        # FDA Drug Recalls: source-specific mapping.
        elif args.source_type == "drug_recall":
            for index, record in enumerate(records):
                openfda = record.get("openfda") or {}
                fields = {
                    "Recall number": record.get("recall_number"),
                    "Event ID": record.get("event_id"),
                    "Status": record.get("status"),
                    "Classification": record.get("classification"),
                    "Product type": record.get("product_type"),
                    "Product description": record.get("product_description"),
                    "Product quantity": record.get("product_quantity"),
                    "Recalling firm": record.get("recalling_firm"),
                    "Reason for recall": record.get("reason_for_recall"),
                    "Recall initiation date": record.get("recall_initiation_date"),
                    "Center classification date": record.get("center_classification_date"),
                    "Report date": record.get("report_date"),
                    "Code information": record.get("code_info"),
                    "More code information": record.get("more_code_info"),
                    "Distribution pattern": record.get("distribution_pattern"),
                    "Voluntary or mandated": record.get("voluntary_mandated"),
                    "Initial firm notification": record.get("initial_firm_notification"),
                    "City": record.get("city"),
                    "State": record.get("state"),
                    "Country": record.get("country"),
                    "OpenFDA brand name": openfda.get("brand_name"),
                    "OpenFDA generic name": openfda.get("generic_name"),
                    "OpenFDA manufacturer name": openfda.get("manufacturer_name"),
                    "OpenFDA product NDC": openfda.get("product_ndc"),
                    "OpenFDA package NDC": openfda.get("package_ndc"),
                    "OpenFDA product type": openfda.get("product_type"),
                    "OpenFDA route": openfda.get("route"),
                    "OpenFDA substance name": openfda.get("substance_name"),
                    "OpenFDA application number": openfda.get("application_number"),
                }
                text = "\n".join(
                    f"{key}: {value}"
                    for key, value in fields.items()
                    if value is not None and value != "" and value != []
                )

                recall_number = str(record.get("recall_number") or "").strip()
                if recall_number:
                    source_id = f"FDA_RECALL|{recall_number}"
                else:
                    # Only one source record currently lacks recall_number.
                    # Keep its original missing value in original_record metadata.
                    source_id = f"FDA_RECALL|missing_number|record_{index}"

                title = (
                    record.get("product_description")
                    or record.get("recalling_firm")
                    or f"FDA recall record {index + 1}"
                )
                published_at = (
                    record.get("report_date")
                    or record.get("center_classification_date")
                    or record.get("recall_initiation_date")
                )

                doc = make_document(
                    **common,
                    title=str(title),
                    text=text,
                    source_id=source_id,
                    published_at=published_at,
                    metadata={
                        "record_number": index + 1,
                        "event_id": record.get("event_id"),
                        "recall_number": record.get("recall_number"),
                        "original_record": record,
                    },
                )
                if doc:
                    yield doc

        # Generic JSON handling for other sources.
        else:
            for index, record in enumerate(records):
                text = "\n".join(flatten(record))
                source_id = next(
                    (
                        str(record[key])
                        for key in ("id", "report_id", "product_ndc", "application_number")
                        if record.get(key)
                    ),
                    None,
                )
                published = next(
                    (
                        str(record[key])
                        for key in ("report_date", "effective_time", "published_at", "last_updated", "termination_date")
                        if record.get(key)
                    ),
                    None,
                )
                title = (
                    record.get("title")
                    or record.get("product_name")
                    or record.get("product_description")
                    or f"{path.stem} record {index + 1}"
                )
                doc = make_document(
                    **common,
                    title=str(title),
                    text=text,
                    source_id=source_id,
                    published_at=published,
                    metadata={"record_number": index + 1, "original_record": record},
                )
                if doc:
                    yield doc


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_path = Path(__file__).resolve().parents[1] / "schema.sql"
    with sqlite3.connect(db_path) as conn:
        conn.executescript(schema_path.read_text(encoding="utf-8"))


def save_documents(db_path: Path, docs: Iterable[dict[str, Any]]) -> tuple[int, int]:
    inserted_or_updated = duplicates = 0
    with sqlite3.connect(db_path) as conn:
        for doc in docs:
            existing = conn.execute(
                "SELECT document_id FROM documents WHERE content_hash = ? "
                "AND document_id != ? LIMIT 1",
                (doc["content_hash"], doc["document_id"]),
            ).fetchone()
            duplicate_of = existing[0] if existing else None
            if duplicate_of:
                duplicates += 1
            doc["duplicate_of"] = duplicate_of
            conn.execute(
                """
                INSERT INTO documents (
                    document_id, source_id, source_name, source_type, source_url,
                    jurisdiction, file_path, file_format, title, text, published_at,
                    retrieved_at, content_hash, duplicate_of, metadata_json,
                    ingestion_version
                ) VALUES (
                    :document_id, :source_id, :source_name, :source_type, :source_url,
                    :jurisdiction, :file_path, :file_format, :title, :text, :published_at,
                    :retrieved_at, :content_hash, :duplicate_of, :metadata_json,
                    :ingestion_version
                )
                ON CONFLICT(document_id) DO UPDATE SET
                    source_id=excluded.source_id,
                    source_type=excluded.source_type,
                    source_url=excluded.source_url,
                    title=excluded.title,
                    text=excluded.text,
                    published_at=excluded.published_at,
                    retrieved_at=excluded.retrieved_at,
                    content_hash=excluded.content_hash,
                    duplicate_of=excluded.duplicate_of,
                    metadata_json=excluded.metadata_json,
                    ingestion_version=excluded.ingestion_version
                """,
                doc,
            )
            inserted_or_updated += 1
        conn.commit()
    return inserted_or_updated, duplicates


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest public pharma supply-chain documents."
    )
    parser.add_argument("--input", required=True, help="File or directory to ingest")
    parser.add_argument("--db", default="data/processed/supplytrace.db")
    parser.add_argument("--source-name", default="Unknown source")
    parser.add_argument(
    "--source-type",
    default="auto",
    help="Document source type or auto for classification"
    )
    parser.add_argument("--source-url", default=None)
    parser.add_argument("--jurisdiction", default=None)
    args = parser.parse_args()

    input_path = Path(args.input)
    paths = [input_path] if input_path.is_file() else sorted(
        p for p in input_path.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED
    )
    paths = [path for path in paths if path.suffix.lower() in SUPPORTED]
    if not paths:
        raise SystemExit(
            "No supported files found. Supported: PDF, HTML, CSV, JSON, TXT."
        )

    init_db(Path(args.db))
    all_docs: list[dict[str, Any]] = []
    for path in paths:
        try:
            all_docs.extend(ingest_file(path, args))
            print(f"Read: {path}")
        except Exception as exc:
            print(f"SKIPPED {path}: {exc}")

    saved, duplicates = save_documents(Path(args.db), all_docs)
    print(f"\nIngested/updated: {saved}")
    print(f"Exact duplicate matches: {duplicates}")
    print(f"Database: {args.db}")


if __name__ == "__main__":
    main()
