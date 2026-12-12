import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)


MODEL_NAME = "cross-encoder/nli-deberta-v3-small"
MAX_LENGTH = 256


class NLIEngine:

    def __init__(self):

        self.device = (
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            MODEL_NAME,
            local_files_only=True
        )

        self.model = (
            AutoModelForSequenceClassification
            .from_pretrained(
                MODEL_NAME,
                local_files_only=True
            )
            .to(self.device)
        )

        self.model.eval()

    def predict(self, premise, hypothesis):

        if not premise.strip() or not hypothesis.strip():

            return {
                "label": "insufficient_evidence",
                "confidence": None,
                "probabilities": {}
            }

        inputs = self.tokenizer(
            premise,
            hypothesis,
            return_tensors="pt",
            truncation=True,
            max_length=MAX_LENGTH
        ).to(self.device)

        with torch.inference_mode():

            logits = self.model(**inputs).logits

            probabilities = torch.softmax(
                logits, dim=-1
            )[0].cpu().tolist()

        predicted_id = max(
            range(len(probabilities)),
            key=probabilities.__getitem__
        )

        labels = self.model.config.id2label

        return {
            "label": labels[predicted_id].lower(),
            "confidence": probabilities[predicted_id],
            "probabilities": {
                labels[i].lower(): score
                for i, score in enumerate(probabilities)
            }
        }


def normalize(value):

    return " ".join(
        str(value or "").casefold().split()
    )


def compare_scope(evidence_a, evidence_b):

    fields = [
        "entity",
        "company",
        "product",
        "date",
        "attribute"
    ]

    differences = []
    missing = []

    for field in fields:

        a = normalize(evidence_a.get(field))
        b = normalize(evidence_b.get(field))

        if not a or not b:
            missing.append(field)

        elif a != b:
            differences.append(field)

    return {
        "comparable": not differences and not missing,
        "differences": differences,
        "missing": missing
    }


def detect_contradiction(
    evidence_a,
    evidence_b,
    nli_engine,
    threshold=0.80
):

    scope = compare_scope(
        evidence_a,
        evidence_b
    )

    result = {
        "document_a": evidence_a.get("document_id"),
        "document_b": evidence_b.get("document_id"),
        "scope": scope,
        "nli": None
    }

    if scope["differences"]:

        result["status"] = "scope_mismatch"

        return result

    if scope["missing"]:

        result["status"] = "insufficient_scope"

        return result

    prediction = nli_engine.predict(
        evidence_a.get("claim", ""),
        evidence_b.get("claim", "")
    )

    result["nli"] = prediction

    if prediction["confidence"] is None:

        result["status"] = "insufficient_evidence"

    elif prediction["confidence"] < threshold:

        result["status"] = "uncertain"

    elif prediction["label"] == "contradiction":

        result["status"] = "potential_contradiction"

    elif prediction["label"] == "entailment":

        result["status"] = "entailment"

    else:

        result["status"] = "neutral"

    return result


def load_shortage_evidence(conn, document_id):

    import json

    row = conn.execute("""
        SELECT
            document_id,
            source_url,
            metadata_json
        FROM documents
        WHERE document_id = ?
          AND source_type = 'drug_shortage'
    """, (document_id,)).fetchone()

    if row is None:
        return None

    doc_id, source_url, metadata_json = row

    record = json.loads(
        metadata_json or "{}"
    ).get("original_record", {})

    drug = record.get("generic_name")
    company = record.get("company_name")
    ndc = record.get("package_ndc")
    presentation = record.get("presentation")
    date = record.get("update_date")
    status = record.get("status")

    product = (
        f"{ndc} | {presentation}"
        if ndc and presentation
        else None
    )

    claim = (
        f"The FDA shortage record for {drug}, "
        f"package NDC {ndc}, listed by {company}, "
        f"updated on {date}, "
        f"reports the status as {status}."
        if status else ""
    )

    return {
        "document_id": doc_id,
        "source_url": source_url,
        "entity": drug,
        "company": company,
        "product": product,
        "date": date,
        "attribute": "shortage_status",
        "status_value": status,
        "initial_posting_date": record.get(
            "initial_posting_date"
        ),
        "update_type": record.get("update_type"),
        "claim": claim
    }


def analyze_shortage_pair(
    conn,
    document_a,
    document_b,
    nli_engine
):

    a = load_shortage_evidence(conn, document_a)
    b = load_shortage_evidence(conn, document_b)

    if a is None or b is None:

        return {
            "status": "insufficient_evidence",
            "document_a": document_a,
            "document_b": document_b
        }

    result = detect_contradiction(
        a, b, nli_engine
    )

    result["evidence_a"] = a
    result["evidence_b"] = b

    statuses = {
        normalize(a["status_value"]),
        normalize(b["status_value"])
    }

    result["different_initial_posting_dates"] = (
        a["initial_posting_date"]
        != b["initial_posting_date"]
    )

    result["different_update_types"] = (
        a["update_type"] != b["update_type"]
    )

    result["status_discrepancy"] = (
        bool(a["status_value"])
        and bool(b["status_value"])
        and len(statuses) > 1
    )

    # Domain-specific interpretation:
    # Current and planned discontinuation are not
    # necessarily mutually exclusive.

    if (
        result["scope"]["comparable"]
        and statuses == {
            "current",
            "to be discontinued"
        }
    ):

        result["status"] = "status_ambiguity"

        result["explanation"] = (
            "Matching product and update-date scope, "
            "but different regulatory status labels. "
            "A current shortage and planned "
            "discontinuation may coexist. "
            "A logical contradiction is not established."
        )

        result["missing_information"] = [
            "Effective discontinuation date",
            "Detailed regulatory status history"
        ]

    return result
