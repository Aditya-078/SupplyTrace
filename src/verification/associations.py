import re

from src.reasoning.answer_generator import (
    load_document,
    original_record,
    normalize
)


def verify_drug(record, drug, source_type):

    target = normalize(drug)

    if not target:
        return None

    if source_type == "drug_shortage":

        if target == normalize(record.get("generic_name")):
            return "generic_name"

    elif source_type == "drug_recall":

        openfda = record.get("openfda") or {}

        names = openfda.get("generic_name") or []

        if isinstance(names, str):
            names = [names]

        if target in [normalize(name) for name in names]:
            return "openfda.generic_name"

        description = normalize(
            record.get("product_description")
        )

        if re.search(
            r"(?<!\w)" + re.escape(target) + r"(?!\w)",
            description
        ):
            return "product_description"

    return None


def verify_associations(investigation):

    checks = []
    cache = {}

    verified_drugs = set()
    verified_companies = set()

    pattern = investigation.get(
        "plan", {}
    ).get("pattern")

    recall_id = investigation.get(
        "plan", {}
    ).get("recall_id")

    for step in investigation.get("steps", []):

        task = step["task"]
        value = step["input"]

        for evidence in step.get("evidence", []):

            doc_id = evidence["document_id"]

            if doc_id not in cache:
                cache[doc_id] = load_document(doc_id)

            document = cache[doc_id]

            if not document:
                continue

            record = original_record(document)
            source_type = document["source_type"]

            field = None
            claim = None

            if task == "retrieve_recall_relationships":

                predicate = evidence.get("predicate")

                if predicate == "RECALLING_FIRM_OF":

                    company = evidence["subject_text"]

                    claim = (
                        f"{company} was the recalling "
                        f"firm for {value}."
                    )

                    if (
                        source_type == "drug_recall"
                        and normalize(record.get("recall_number"))
                        == normalize(value)
                        and normalize(record.get("recalling_firm"))
                        == normalize(company)
                    ):
                        field = "recalling_firm"
                        verified_companies.add(normalize(company))

                elif predicate == "AFFECTS_DRUG":

                    drug = evidence["object_text"]

                    claim = f"Recall {value} concerns {drug}."

                    if (
                        source_type == "drug_recall"
                        and normalize(record.get("recall_number"))
                        == normalize(value)
                    ):
                        field = verify_drug(
                            record, drug, source_type
                        )

                        if field:
                            verified_drugs.add(normalize(drug))

            elif task == "retrieve_other_company_recalls":

                claim = (
                    f"Recall {record.get('recall_number')} "
                    f"is associated with {value}."
                )

                if (
                    source_type == "drug_recall"
                    and normalize(value) in verified_companies
                    and normalize(record.get("recalling_firm"))
                    == normalize(value)
                    and record.get("recall_number")
                    and normalize(record.get("recall_number"))
                    != normalize(recall_id)
                ):
                    field = "recalling_firm"

            elif task in (
                "retrieve_drug_recalls",
                "retrieve_drug_shortages"
            ):

                claim = (
                    f"The {source_type} record "
                    f"concerns {value}."
                )

                expected_type = (
                    "drug_recall"
                    if task == "retrieve_drug_recalls"
                    else "drug_shortage"
                )

                dependency_supported = (
                    not step.get("depends_on")
                    or normalize(value) in verified_drugs
                )

                if (
                    source_type == expected_type
                    and dependency_supported
                ):
                    field = verify_drug(
                        record, value, source_type
                    )

            if claim is None:
                continue

            checks.append({
                "claim": claim,
                "document_id": doc_id,
                "source_url": document.get("source_url"),
                "step": step["step"],
                "task": task,
                "input": value,
                "field": field,
                "method": "original_record_check",
                "status": "supported" if field else "unverified"
            })

    return {
        "checked": len(checks),
        "supported": sum(
            item["status"] == "supported"
            for item in checks
        ),
        "unverified": sum(
            item["status"] == "unverified"
            for item in checks
        ),
        "checks": checks
    }
