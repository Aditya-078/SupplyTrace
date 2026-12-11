
import json
import sqlite3

from extract_entities import extract_entities

from text_alignment import find_text_span

DB_PATH = "data/processed/supplytrace.db"


def normalize_text(text):
    return " ".join(text.casefold().split())


def extract_text_relationships(
    document_id,
    source_type,
    metadata_json,
    document_text,
):

    relationships = []

    metadata = json.loads(metadata_json)
    record = metadata.get("original_record", {})

    # Initially support recall product descriptions.
    if source_type != "drug_recall":
        return relationships

    recall_id = (
        record.get("recall_number")
        or f"recall:{document_id}"
    )

    product_description = record.get(
        "product_description"
    )

    if not isinstance(product_description, str):
        return relationships

    if not product_description.strip():
        return relationships

    entities = extract_entities(product_description)

    relation_mapping = {
        "DRUG": "AFFECTS_DRUG",
        "NDC": "AFFECTS_NDC",
        "DOSAGE": "MENTIONS_DOSAGE",
    }

    seen = set()

    # Locate evidence in the ingested document.
    field_span = find_text_span(
    document_text,
    product_description
)

    for entity in entities:

        label = entity["label"]

        if label not in relation_mapping:
            continue

        predicate = relation_mapping[label]
        object_text = entity["text"]
        object_normalized = normalize_text(object_text)

        key = (predicate, object_normalized)

        if key in seen:
            continue

        seen.add(key)

        evidence_start = None
        evidence_end = None
        evidence_text = product_description
        
        if field_span is not None:
        
            evidence_start, evidence_end = field_span
        
            evidence_text = document_text[
                evidence_start:evidence_end
            ]
        if evidence_start is not None:

          assert (
              document_text[evidence_start:evidence_end]
              == evidence_text
          ), "Evidence alignment mismatch"

        relationships.append({

            "document_id": document_id,

            "subject_text": recall_id,
            "subject_type": "RECALL",
            "subject_normalized": normalize_text(recall_id),

            "predicate": predicate,

            "object_text": object_text,
            "object_type": label,
            "object_normalized": object_normalized,

            "evidence_text": evidence_text,
            "evidence_field": "product_description",

            "evidence_start": evidence_start,
            "evidence_end": evidence_end,

            "extraction_method": "ner_rule",
        })

    return relationships


if __name__ == "__main__":

    with sqlite3.connect(DB_PATH) as conn:

        documents = conn.execute("""
            SELECT
                document_id,
                source_type,
                metadata_json,
                text
            FROM documents
            WHERE source_type = 'drug_recall'
              AND duplicate_of IS NULL
            ORDER BY document_id
            LIMIT 5
        """).fetchall()

    total = 0

    print("TEXT-BASED RELATIONSHIP EXTRACTION")
    print("=" * 70)

    for document in documents:

        relationships = extract_text_relationships(
            *document
        )

        print("\nDOCUMENT:", document[0])
        print("RELATIONSHIPS:", len(relationships))
        print("-" * 70)

        for rel in relationships:

            print(
                f"{rel['subject_text']} "
                f"--[{rel['predicate']}]--> "
                f"{rel['object_text']}"
            )

        total += len(relationships)

    print("\nDocuments processed:", len(documents))
    print("Total relationships:", total)
