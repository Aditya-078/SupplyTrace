import os
import re
import sqlite3

DB_PATH = os.environ.get(
    "SUPPLYTRACE_DB",
    "data/processed/supplytrace.db"
)

RECALL_PATTERN = re.compile(
    r"\bD-\d{1,4}-\d{4}\b",
    re.IGNORECASE
)


def decompose_query(query):

    recall = RECALL_PATTERN.search(query)

    if recall and re.search(
        r"\b(?:other|additional)\s+recalls?\b",
        query,
        re.IGNORECASE
    ):
        return {
            "pattern": "recall_to_company_recalls",
            "recall_id": recall.group().upper()
        }

    if recall and re.search(
        r"\bshortages?\b",
        query,
        re.IGNORECASE
    ):
        return {
            "pattern": "recall_to_shortage",
            "recall_id": recall.group().upper(),
            "steps": [
                {
                    "id": 1,
                    "task": "retrieve_recall_relationships",
                    "depends_on": []
                },
                {
                    "id": 2,
                    "task": "retrieve_drug_shortages",
                    "depends_on": [1]
                }
            ]
        }

    drug = re.search(
        r"\brecalls?\s+and\s+shortages?\s+"
        r"(?:for|of)\s+(.+?)[?.!]*$",
        query,
        re.IGNORECASE
    )

    if drug:
        return {
            "pattern": "drug_recalls_and_shortages",
            "drug": drug.group(1).strip()
        }

    return None


def retrieve_recall(conn, recall_id):

    rows = conn.execute("""
        SELECT
            r.subject_text,
            r.predicate,
            r.object_text,
            r.evidence_text,
            d.document_id,
            d.source_type,
            d.source_url,
            d.published_at
        FROM relationships r
        JOIN documents d
            ON r.document_id = d.document_id
        WHERE (
            r.subject_normalized = ?
            OR r.object_normalized = ?
        )
        AND d.source_type = 'drug_recall'
        AND d.duplicate_of IS NULL
        ORDER BY r.relationship_id
    """, (
        recall_id.casefold(),
        recall_id.casefold()
    )).fetchall()

    return [dict(row) for row in rows]


def retrieve_shortages(conn, drug):

    rows = conn.execute("""
        SELECT DISTINCT
            d.document_id,
            d.title,
            d.source_type,
            d.source_url,
            d.published_at,
            d.text,
            r.object_text AS matched_drug,
            r.evidence_text
        FROM relationships r
        JOIN documents d
            ON r.document_id = d.document_id
        WHERE r.predicate = 'AFFECTS_DRUG'
          AND r.object_normalized = ?
          AND d.source_type = 'drug_shortage'
          AND d.duplicate_of IS NULL
        ORDER BY d.published_at DESC
    """, (drug.casefold(),)).fetchall()

    return [dict(row) for row in rows]


def investigate(query):

    plan = decompose_query(query)

    if plan is None:
        return {
            "query": query,
            "status": "unsupported_pattern",
            "steps": [],
            "findings": {},
            "missing_information": [
                "No supported investigation pattern detected."
            ]
        }

    result = {
        "query": query,
        "status": "completed",
        "plan": plan,
        "steps": [],
        "findings": {},
        "missing_information": []
    }

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:

        # STEP 1: Retrieve recall evidence

        recall_id = plan["recall_id"]

        recall_evidence = retrieve_recall(
            conn, recall_id
        )

        result["steps"].append({
            "step": 1,
            "task": "retrieve_recall_relationships",
            "input": recall_id,
            "evidence": recall_evidence
        })

        if not recall_evidence:

            result["status"] = "insufficient_evidence"

            result["missing_information"].append(
                f"No recall evidence found for {recall_id}."
            )

            return result

        # Extract intermediate entities

        companies = sorted({
            row["subject_text"]
            for row in recall_evidence
            if row["predicate"] == "RECALLING_FIRM_OF"
        })

        drugs = sorted({
            row["object_text"]
            for row in recall_evidence
            if row["predicate"] == "AFFECTS_DRUG"
        })

        result["findings"]["recall_id"] = recall_id
        result["findings"]["companies"] = companies
        result["findings"]["drugs"] = drugs

        if not companies:
            result["missing_information"].append(
                "Recalling firm could not be established."
            )

        if not drugs:

            result["status"] = "partial"

            result["missing_information"].append(
                "Affected drug could not be established."
            )

            return result

        # STEP 2: Use extracted drugs to find shortages

        shortage_findings = []

        for drug in drugs:

            shortage_evidence = retrieve_shortages(
                conn, drug
            )

            result["steps"].append({
                "step": 2,
                "task": "retrieve_drug_shortages",
                "depends_on": [1],
                "input": drug,
                "evidence": shortage_evidence
            })

            shortage_findings.append({
                "drug": drug,
                "matching_records": len({
                    row["document_id"]
                    for row in shortage_evidence
                }),
                "match_scope": "drug_name",
                "evidence_found": bool(shortage_evidence)
            })

            if not shortage_evidence:

                result["missing_information"].append(
                    f"No matching shortage relationships "
                    f"found for {drug}."
                )

        result["findings"]["shortages"] = shortage_findings

        if result["missing_information"]:
            result["status"] = "partial"

        return result

    finally:
        conn.close()


def retrieve_company_recalls(conn, company, exclude_id):

    rows = conn.execute("""
        SELECT DISTINCT
            d.document_id,
            d.title,
            d.text,
            d.source_type,
            d.source_url,
            d.published_at,
            r.object_text AS recall_id,
            r.evidence_text
        FROM relationships r
        JOIN documents d
            ON r.document_id = d.document_id
        WHERE r.predicate = 'RECALLING_FIRM_OF'
          AND r.subject_normalized = ?
          AND r.object_normalized != ?
          AND d.source_type = 'drug_recall'
          AND d.duplicate_of IS NULL
        ORDER BY d.published_at DESC
    """, (
        company.casefold(),
        exclude_id.casefold()
    )).fetchall()

    return [dict(row) for row in rows]


def retrieve_drug_recalls(conn, drug):

    rows = conn.execute("""
        SELECT DISTINCT
            d.document_id,
            d.title,
            d.text,
            d.source_type,
            d.source_url,
            d.published_at,
            r.object_text AS matched_drug,
            r.evidence_text
        FROM relationships r
        JOIN documents d
            ON r.document_id = d.document_id
        WHERE r.predicate = 'AFFECTS_DRUG'
          AND r.object_normalized = ?
          AND d.source_type = 'drug_recall'
          AND d.duplicate_of IS NULL
        ORDER BY d.published_at DESC
    """, (drug.casefold(),)).fetchall()

    return [dict(row) for row in rows]


investigate_recall_shortage = investigate


def investigate(query):

    recall = RECALL_PATTERN.search(query)

    company_pattern = (
        recall
        and re.search(
            r"\b(?:other|additional)\s+recalls?\b",
            query,
            re.IGNORECASE
        )
    )

    drug_pattern = re.search(
        r"\brecalls?\s+and\s+shortages?\s+"
        r"(?:for|of)\s+(.+?)[?.!]*$",
        query,
        re.IGNORECASE
    )

    if not company_pattern and not drug_pattern:
        return investigate_recall_shortage(query)

    result = {
        "query": query,
        "status": "completed",
        "steps": [],
        "findings": {},
        "missing_information": []
    }

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    def add_step(task, value, evidence, depends_on=None):

        result["steps"].append({
            "step": len(result["steps"]) + 1,
            "task": task,
            "input": value,
            "depends_on": depends_on or [],
            "evidence": evidence
        })

        if not evidence:
            result["missing_information"].append(
                f"No matching evidence for {task}: {value}"
            )

    try:

        if company_pattern:

            recall_id = recall.group().upper()

            result["plan"] = {
                "pattern": "recall_to_company_recalls",
                "recall_id": recall_id
            }

            evidence = retrieve_recall(conn, recall_id)

            add_step(
                "retrieve_recall_relationships",
                recall_id,
                evidence
            )

            companies = sorted({
                row["subject_text"]
                for row in evidence
                if row["predicate"] == "RECALLING_FIRM_OF"
            })

            result["findings"]["companies"] = companies

            if not companies:
                result["missing_information"].append(
                    "Recalling firm could not be established."
                )

            company_findings = []

            for company in companies:

                matches = retrieve_company_recalls(
                    conn, company, recall_id
                )

                add_step(
                    "retrieve_other_company_recalls",
                    company,
                    matches,
                    depends_on=[1]
                )

                company_findings.append({
                    "company": company,
                    "matching_records": len({
                        row["document_id"]
                        for row in matches
                    })
                })

            result["findings"]["other_recalls"] = (
                company_findings
            )

        else:

            drug = drug_pattern.group(1).strip()

            result["plan"] = {
                "pattern": "drug_recalls_and_shortages",
                "drug": drug
            }

            recalls = retrieve_drug_recalls(conn, drug)
            shortages = retrieve_shortages(conn, drug)

            add_step(
                "retrieve_drug_recalls",
                drug,
                recalls
            )

            add_step(
                "retrieve_drug_shortages",
                drug,
                shortages
            )

            result["findings"] = {
                "drug": drug,
                "recall_documents": len({
                    row["document_id"]
                    for row in recalls
                }),
                "shortage_documents": len({
                    row["document_id"]
                    for row in shortages
                }),
                "match_scope": "drug_name"
            }

        if result["missing_information"]:

            result["status"] = (
                "partial"
                if any(
                    step["evidence"]
                    for step in result["steps"]
                )
                else "insufficient_evidence"
            )

        return result

    finally:
        conn.close()
