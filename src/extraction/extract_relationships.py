
import json
import sqlite3


DB_PATH = "data/processed/supplytrace.db"


def normalize_text(text):
    return " ".join(str(text).casefold().split())


def extract_relationships(document_id, source_type, metadata_json):

    metadata = json.loads(metadata_json)
    record = metadata.get("original_record", {})
    openfda = record.get("openfda") or {}

    relationships = []

    
    def add_relationship(
        subject,
        subject_type,
        predicate,
        obj,
        object_type,
        field,
        evidence,
    ):

        if subject is None or obj is None:
            return

        # Handle fields containing multiple values.
        if isinstance(obj, list):

            for item in obj:

                add_relationship(
                    subject,
                    subject_type,
                    predicate,
                    item,
                    object_type,
                    field,
                    evidence,
                )

            return

        subject = str(subject).strip()
        obj = str(obj).strip()

        if not subject or not obj:
            return

        relationships.append({
            "document_id": document_id,

            "subject_text": subject,
            "subject_type": subject_type,
            "subject_normalized": normalize_text(subject),

            "predicate": predicate,

            "object_text": obj,
            "object_type": object_type,
            "object_normalized": normalize_text(obj),

            "evidence_text": evidence,
            "evidence_field": field,
            "evidence_start": None,
            "evidence_end": None,

            "extraction_method": "metadata",
        })

    # ==========================================
    # DRUG RECALL RELATIONSHIPS
    # ==========================================

    if source_type == "drug_recall":

        recall_id = (
            record.get("recall_number")
            or f"recall:{document_id}"
        )

        fields = [
            ("classification", "HAS_RECALL_CLASS", "RECALL_CLASS"),
            ("status", "HAS_STATUS", "STATUS"),
            ("reason_for_recall", "HAS_RECALL_REASON", "REASON"),
            ("recall_initiation_date", "INITIATED_ON", "DATE"),
            ("product_description", "HAS_PRODUCT_DESCRIPTION", "PRODUCT_DESCRIPTION"),
        ]

        for field, predicate, object_type in fields:

            value = record.get(field)

            add_relationship(
                recall_id,
                "RECALL",
                predicate,
                value,
                object_type,
                field,
                f"{field}: {value}",
            )

        firm = record.get("recalling_firm")

        add_relationship(
            firm,
            "ORG",
            "RECALLING_FIRM_OF",
            recall_id,
            "RECALL",
            "recalling_firm",
            f"recalling_firm: {firm}",
        )

        for drug in openfda.get("generic_name") or []:

            add_relationship(
                recall_id,
                "RECALL",
                "AFFECTS_DRUG",
                drug,
                "DRUG",
                "openfda.generic_name",
                f"openfda.generic_name: {drug}",
            )

        for ndc in openfda.get("package_ndc") or []:

            add_relationship(
                recall_id,
                "RECALL",
                "AFFECTS_NDC",
                ndc,
                "NDC",
                "openfda.package_ndc",
                f"openfda.package_ndc: {ndc}",
            )

    # ==========================================
    # DRUG SHORTAGE RELATIONSHIPS
    # ==========================================

    elif source_type == "drug_shortage":

        shortage_id = f"shortage:{document_id}"

        fields = [
            ("generic_name", "AFFECTS_DRUG", "DRUG"),
            ("status", "HAS_STATUS", "STATUS"),
            ("company_name", "HAS_LISTED_COMPANY", "ORG"),
            ("package_ndc", "AFFECTS_NDC", "NDC"),
            ("initial_posting_date", "FIRST_POSTED_ON", "DATE"),
            ("update_date", "UPDATED_ON", "DATE"),
            ("change_date", "CHANGED_ON", "DATE"),
            ("presentation", "HAS_PRESENTATION", "PRODUCT_DESCRIPTION"),
            ("dosage_form", "HAS_DOSAGE_FORM", "DOSAGE_FORM"),
            ("therapeutic_category", "HAS_THERAPEUTIC_CATEGORY", "CATEGORY"),
        ]

        for field, predicate, object_type in fields:

            value = record.get(field)

            add_relationship(
                shortage_id,
                "SHORTAGE",
                predicate,
                value,
                object_type,
                field,
                f"{field}: {value}",
            )

    return relationships


if __name__ == "__main__":

    with sqlite3.connect(DB_PATH) as conn:

        documents = []

        for source_type in ["drug_recall", "drug_shortage"]:

            rows = conn.execute("""
                SELECT
                    document_id,
                    source_type,
                    metadata_json
                FROM documents
                WHERE source_type = ?
                  AND duplicate_of IS NULL
                  AND metadata_json IS NOT NULL
                ORDER BY document_id
                LIMIT 2
            """, (source_type,)).fetchall()

            documents.extend(rows)

    total = 0

    print("RELATIONSHIP EXTRACTION")
    print("=" * 70)

    for document_id, source_type, metadata_json in documents:

        relationships = extract_relationships(
            document_id,
            source_type,
            metadata_json,
        )

        print("\nDOCUMENT:", document_id)
        print("SOURCE TYPE:", source_type)
        print("RELATIONSHIPS:", len(relationships))
        print("-" * 70)

        for rel in relationships:

            print(
                f"{rel['subject_text']} "
                f"--[{rel['predicate']}]--> "
                f"{rel['object_text']}"
            )

        total += len(relationships)

    print("\nTotal documents:", len(documents))
    print("Total relationships:", total)
