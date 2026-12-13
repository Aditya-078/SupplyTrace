import re
import sqlite3
import time

from itertools import combinations
from collections import defaultdict

from src.retrieval.adaptive import AdaptiveSearch

from src.reasoning.answer_generator import (
    AnswerGenerator,
    load_document,
    original_record,
    normalize,
    DB_PATH
)

from src.reasoning.nli import analyze_shortage_pair
from src.verification.associations import verify_associations
from src.reasoning.extractive import extract_evidence


class InvestigationPipeline:

    def __init__(self):

        self.search = AdaptiveSearch()
        self.generator = AnswerGenerator()

    def detect_conflicts(self, documents):

        groups = defaultdict(list)
        conflicts = []

        for document in documents:

            if document["source_type"] != "drug_shortage":
                continue

            record = original_record(document)

            fields = [
                "generic_name",
                "company_name",
                "package_ndc",
                "presentation",
                "update_date"
            ]

            key = tuple(
                normalize(record.get(field))
                for field in fields
            )

            if all(key):

                groups[key].append({
                    "document_id": document["document_id"],
                    "status": normalize(record.get("status"))
                })

        with sqlite3.connect(DB_PATH) as conn:

            conn.row_factory = sqlite3.Row

            for group in groups.values():

                for a, b in combinations(group, 2):

                    if not a["status"] or not b["status"]:
                        continue

                    if a["status"] == b["status"]:
                        continue

                    result = analyze_shortage_pair(
                        conn,
                        a["document_id"],
                        b["document_id"],
                        self.generator.nli
                    )

                    conflicts.append(result)

        return conflicts

    def document_fact(self, document):

        record = original_record(document)
        source_type = document["source_type"]

        if source_type == "drug_recall":

            recall_id = record.get("recall_number")

            if not recall_id:
                return None

            fields = {
                "classification": "Classification",
                "recalling_firm": "Recalling firm",
                "reason_for_recall": "Recall reason",
                "status": "Recorded status"
            }

            parts = [
                f"Recall {recall_id}"
            ]

        elif source_type == "drug_shortage":

            drug = record.get("generic_name")

            if not drug:
                return None

            fields = {
                "company_name": "Listed company",
                "package_ndc": "Package NDC",
                "status": "Reported status",
                "update_date": "Record update date"
            }

            parts = [drug]

        else:
            return None

        for field, label in fields.items():

            value = record.get(field)

            if value:
                parts.append(f"{label}: {value}")

        return {
            "claim": "; ".join(parts) + ".",
            "document_id": document["document_id"],
            "source_url": document.get("source_url"),
            "method": "original_record_extraction",
            "status": "source_reported"
        }

    def exact_match(self, query, document):

        record = original_record(document)

        recall = re.search(
            r"\bD-\d{1,4}-\d{4}\b",
            query,
            re.IGNORECASE
        )

        if recall:

            original_id = record.get("recall_number")

            if original_id:

                return (
                    normalize(recall.group())
                    == normalize(original_id)
                )

            if document.get("source_name") == "User upload":

                identifiers = re.findall(
                    r"\bRecall\s+number\s*:\s*(D-\d{1,4}-\d{4})\b",
                    document.get("text") or "",
                    flags=re.IGNORECASE
                )

                return normalize(recall.group()) in {
                    normalize(identifier)
                    for identifier in identifiers
                }

            return False

        ndc = re.search(
            r"\b\d{4,5}-\d{3,4}-\d{1,2}\b",
            query
        )

        if ndc:

            values = [record.get("package_ndc")]

            openfda = record.get("openfda") or {}

            for field in ["package_ndc", "product_ndc"]:

                value = openfda.get(field) or []

                values.extend(
                    value if isinstance(value, list)
                    else [value]
                )

            return ndc.group() in values

        return False

    def synthesize(self, query, route, results):

        answer = self.generator.generate(
            query, route, results
        )

        answer["inferences"] = []
        answer["evidence_records"] = []
        answer["investigation"] = None
        answer["status"] = "insufficient_evidence"

        documents = {}

        for item in results:

            doc_id = item.get("document_id")

            if doc_id and doc_id not in documents:

                document = load_document(doc_id)

                if document:
                    documents[doc_id] = document

        documents = list(documents.values())

        if route == "unsupported":

            answer["answer"] = (
                "This question is outside the supported "
                "investigation scope."
            )

            answer["status"] = "unsupported"

            return answer

        if route == "relationship":

            if answer["supported_facts"]:

                answer["status"] = "supported"

            if answer["conflicts"]:

                answer["status"] = "needs_review"

                answer["answer"] += (
                    "\nSome generated claims failed "
                    "verification and require review."
                )

            if not answer["supported_facts"]:

                answer["missing_information"].append(
                    "No requested fact was verified."
                )

            return answer

        if route == "bm25":

            documents = [
                document
                for document in documents
                if self.exact_match(query, document)
            ]

        if route == "temporal":

            routing = self.search.last_routing

            start = routing["start_year"]
            end = routing["end_year"]

            documents = [
                document
                for document in documents
                if (
                    str(document.get("published_at") or "")[:4].isdigit()
                    and start <= int(
                        str(document["published_at"])[:4]
                    ) <= end
                )
            ]

        if route == "multi_step":

            investigation = self.search.last_investigation or {}

            answer["investigation"] = investigation

            verification = verify_associations(investigation)

            answer["association_verification"] = verification

            for check in verification["checks"]:

                if check["status"] == "supported":

                    answer["supported_facts"].append(check)

                else:

                    answer["unverified_claims"].append(check)

            answer["missing_information"].extend(
                investigation.get("missing_information", [])
            )

            lines = []

            for step in investigation.get("steps", []):

                ids = {
                    item["document_id"]
                    for item in step.get("evidence", [])
                    if item.get("document_id")
                }

                lines.append(
                    f"Step {step['step']}: "
                    f"{step['task']} for {step['input']} "
                    f"returned {len(ids)} distinct records."
                )

            pattern = investigation.get(
                "plan", {}
            ).get("pattern")

            if pattern in (
                "drug_recalls_and_shortages",
                "recall_to_shortage"
            ):

                answer["inferences"].append(
                    "The investigation connects records "
                    "through extracted drug names. "
                    "This does not establish identical "
                    "products, manufacturers or causation."
                )

            answer["answer"] = (
                "\n".join(lines)
                if documents and lines
                else "Insufficient evidence to complete "
                     "this investigation."
            )

            answer["status"] = investigation.get(
                "status", "insufficient_evidence"
            )

            if verification["unverified"]:

                answer["status"] = "partial"

                answer["missing_information"].append(
                    "Some extracted associations could not "
                    "be verified against original records."
                )

            answer["answer"] += (
                f"\nAssociation verification: "
                f"{verification['supported']} of "
                f"{verification['checked']} checks supported."
            )

        elif route in ("bm25", "temporal"):

            if documents:

                answer["answer"] = (
                    f"Found {len(documents)} matching "
                    "records in the returned results."
                )

                answer["status"] = "records_found"

            else:

                answer["answer"] = (
                    "No matching records could be established."
                )

                answer["missing_information"].append(
                    "No record satisfied the requested constraints."
                )

        else:

            # Semantic relevance does not establish
            # that a document answers the question.

            answer["answer"] = (
                "Candidate evidence was retrieved, but "
                "a direct answer could not be independently "
                "verified."
                if documents
                else "Insufficient evidence."
            )

            answer["missing_information"].append(
                "Direct support for the requested answer."
            )

        if route in ("hybrid", "semantic"):

            passages = extract_evidence(
                query,
                documents,
                model=self.search.hybrid.semantic.model
            )

            answer["extracted_passages"] = passages

            if passages:

                answer["answer"] = (
                    "Relevant source passages:\n"
                    + "\n".join(
                        item["claim"]
                        for item in passages
                    )
                    + "\nThese passages are source-reported "
                      "evidence, not a verified direct answer."
                )

                answer["status"] = "evidence_found"

                answer["missing_information"] = [
                    "A direct answer has not been independently verified."
                ]

        for document in documents:

            fact = self.document_fact(document)

            if fact:

                answer["evidence_records"].append(fact)

            else:

                answer["evidence_records"].append({
                    "document_id": document["document_id"],
                    "source_url": document.get("source_url"),
                    "status": "candidate_evidence",
                    "claim": document.get("title"),
                    "text": document.get("text")
                })

        answer["sources"] = [
            {
                "document_id": document["document_id"],
                "title": document.get("title"),
                "source_url": document.get("source_url"),
                "published_at": document.get("published_at")
            }
            for document in documents
        ]

        answer["conflicts"].extend(
            self.detect_conflicts(documents)
        )

        for conflict in answer["conflicts"]:

            answer["missing_information"].extend(
                conflict.get("missing_information", [])
            )

        if answer["conflicts"]:

            answer["answer"] += (
                "\nRegulatory status discrepancies "
                "were detected. Inspect the conflict analysis."
            )

        if route in ("bm25", "temporal"):

            facts = [
                item["claim"]
                for item in answer["evidence_records"]
                if item["status"] == "source_reported"
            ]

            if facts:
                answer["answer"] += "\n" + "\n".join(facts)

        answer["missing_information"] = list(
            dict.fromkeys(answer["missing_information"])
        )

        return answer

    def run(self, query, top_k=5):

        start = time.perf_counter()

        route, results = self.search.search(
            query,
            top_k=top_k
        )

        answer = self.synthesize(
            query, route, results
        )

        attempts = [{
            "route": route,
            "top_k": top_k,
            "retrieved": len(results),
            "status": answer["status"]
        }]

        # One bounded additional retrieval attempt.
        # Preserve the original query and constraints.

        if (
            answer["status"] == "insufficient_evidence"
            and route not in ("unsupported", "multi_step")
        ):

            retry_k = min(max(top_k * 3, 15), 20)

            route, results = self.search.search(
                query,
                top_k=retry_k
            )

            answer = self.synthesize(
                query, route, results
            )

            attempts.append({
                "route": route,
                "top_k": retry_k,
                "retrieved": len(results),
                "status": answer["status"]
            })

        answer["retrieval_attempts"] = attempts

        answer["latency_ms"] = (
            time.perf_counter() - start
        ) * 1000

        return answer
