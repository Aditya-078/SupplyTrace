import os
import json
import sqlite3

from src.reasoning.nli import NLIEngine
from src.verification.verifier import ClaimVerifier


DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)


PREDICATE_FIELDS = {
    "HAS_RECALL_REASON": "reason_for_recall",
    "HAS_RECALL_CLASS": "classification",
    "HAS_STATUS": "status",
    "RECALLING_FIRM_OF": "recalling_firm"
}


def normalize(value):

    return " ".join(
        str(value or "").casefold().split()
    )


def load_document(document_id):

    with sqlite3.connect(DB_PATH) as conn:

        conn.row_factory = sqlite3.Row

        row = conn.execute("""
            SELECT *
            FROM documents
            WHERE document_id = ?
        """, (document_id,)).fetchone()

        return dict(row) if row else None


def original_record(document):

    metadata = json.loads(
        document.get("metadata_json") or "{}"
    )

    return metadata.get("original_record", {})


def generate_relationship_claim(relationship):

    subject = relationship.get("subject_text", "")
    predicate = relationship.get("predicate", "")
    obj = relationship.get("object_text", "")

    templates = {
        "HAS_RECALL_REASON":
            f"Recall {subject} was issued due to {obj}.",

        "HAS_RECALL_CLASS":
            f"Recall {subject} was classified as {obj}.",

        "HAS_STATUS":
            f"The recorded status of {subject} is {obj}.",

        "RECALLING_FIRM_OF":
            f"{subject} was the recalling firm for {obj}.",

        "AFFECTS_DRUG":
            f"Record {subject} concerns the drug {obj}."
    }

    return templates.get(
        predicate,
        f"{subject} {predicate.replace('_', ' ').lower()} {obj}."
    )


class AnswerGenerator:

    def __init__(self, nli_engine=None):

        self.nli = nli_engine or NLIEngine()
        self.verifier = ClaimVerifier(self.nli)

    def verify_relationship(self, relationship):

        claim = generate_relationship_claim(
            relationship
        )

        document_id = relationship.get("document_id")
        document = load_document(document_id)

        result = {
            "claim": claim,
            "document_id": document_id,
            "source_url": None,
            "status": "insufficient_evidence",
            "method": None
        }

        if document is None:
            return result

        result["source_url"] = document.get("source_url")

        record = original_record(document)

        predicate = relationship.get("predicate")
        field = PREDICATE_FIELDS.get(predicate)

        subject = relationship.get("subject_text")
        obj = relationship.get("object_text")

        # Verify the original recall identifier
        # and attribute independently.

        if (
            field
            and document.get("source_type") == "drug_recall"
        ):

            recall_id = (
                obj
                if predicate == "RECALLING_FIRM_OF"
                else subject
            )

            claimed_value = (
                subject
                if predicate == "RECALLING_FIRM_OF"
                else obj
            )

            actual_value = record.get(field)
            actual_recall = record.get("recall_number")

            result["method"] = "structured_field"
            result["field"] = field
            result["original_value"] = actual_value
            result["claimed_value"] = claimed_value

            if not actual_value or not actual_recall:

                result["status"] = "insufficient_evidence"

            elif normalize(recall_id) != normalize(actual_recall):

                result["status"] = "unverified"

            elif normalize(claimed_value) == normalize(actual_value):

                result["status"] = "supported"

            else:

                result["status"] = "contradicted"

            return result

        # For other relationships, verify against
        # an actual passage from the source document.

        passage = relationship.get("evidence_text") or ""
        source_text = document.get("text") or ""

        if (
            passage
            and normalize(passage) in normalize(source_text)
        ):

            verification = self.verifier.verify(
                claim,
                [{
                    "document_id": document_id,
                    "source_url": result["source_url"],
                    "text": passage
                }]
            )

            result["status"] = verification["status"]
            result["method"] = "nli"
            result["verification"] = verification

        return result

    def generate(self, query, route, results):

        answer = {
            "query": query,
            "route": route,
            "answer": "",
            "supported_facts": [],
            "unverified_claims": [],
            "conflicts": [],
            "missing_information": [],
            "sources": []
        }

        if not results:

            answer["answer"] = (
                "Insufficient evidence to answer this question."
            )

            answer["missing_information"].append(
                "No matching evidence was retrieved."
            )

            return answer

        if route == "relationship":

            for relationship in results:

                verified = self.verify_relationship(
                    relationship
                )

                status = verified["status"]

                if status == "supported":

                    answer["supported_facts"].append(
                        verified
                    )

                elif status in (
                    "contradicted",
                    "conflicting_evidence"
                ):

                    answer["conflicts"].append(
                        verified
                    )

                else:

                    answer["unverified_claims"].append(
                        verified
                    )

            facts = list(dict.fromkeys(
                item["claim"]
                for item in answer["supported_facts"]
            ))

            answer["answer"] = (
                "\n".join(facts)
                if facts
                else "No claim could be verified."
            )

        else:

            # Other retrieval routes will be integrated
            # in the next step.

            answer["answer"] = (
                "Relevant evidence was retrieved, "
                "but answer synthesis for this route "
                "is not yet implemented."
            )

        for item in results:

            document_id = item.get("document_id")

            if not document_id:
                continue

            document = load_document(document_id)

            if document:

                source = {
                    "document_id": document_id,
                    "title": document.get("title"),
                    "source_url": document.get("source_url"),
                    "published_at": document.get("published_at")
                }

                if source not in answer["sources"]:

                    answer["sources"].append(source)

        return answer
