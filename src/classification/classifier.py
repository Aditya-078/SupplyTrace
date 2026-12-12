
import re
import joblib

from pathlib import Path
from functools import lru_cache


MODEL_PATH = Path(
    "models/document_classifier_baseline.joblib"
)

CONFIDENCE_THRESHOLD = 0.80


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(MODEL_PATH)


def classify_document(text: str) -> dict:

    if not text or not text.strip():
        return {
            "source_type": "unknown",
            "method": "empty_input",
            "confidence": None
        }

    normalized = " ".join(text.lower().split())

    # Rule 1: Regulatory report
    if (
        "report to congress" in normalized
        and "drug shortages" in normalized
    ):
        return {
            "source_type": "regulatory_report",
            "method": "rule",
            "confidence": None
        }

    # Rule 2: FDA recall record
    if (
        re.search(r"\brecall number:\s*d-\d+-\d{4}\b", normalized)
        and "reason for recall:" in normalized
    ):
        return {
            "source_type": "drug_recall",
            "method": "rule",
            "confidence": None
        }

    # Rule 3: FDA shortage record
    if (
        "generic name:" in normalized
        and "therapeutic category:" in normalized
        and "initial posting date:" in normalized
    ):
        return {
            "source_type": "drug_shortage",
            "method": "rule",
            "confidence": None
        }

     # Rule 4: Unstructured recall descriptions
    recall_pattern = (
        r"\b(recall\w*|withdraw\w*|remov\w*)\b"
    )

    pharmaceutical_pattern = (
        r"\b(drugs?|medicines?|medications?|"
        r"pharmaceutical\w*|tablets?|capsules?|"
        r"antibiotics?|injectables?)\b"
    )

    shortage_pattern = (
        r"\b(shortage\w*|limited availability|"
        r"supply disruption|insufficient supply|"
        r"cannot meet current demand)\b"
    )

    pharmaceutical = bool(
        re.search(pharmaceutical_pattern, normalized)
    )

    recall = pharmaceutical and bool(
        re.search(recall_pattern, normalized)
    )

    shortage = pharmaceutical and bool(
        re.search(shortage_pattern, normalized)
    )

    if recall != shortage:
        return {
            "source_type": (
                "drug_recall" if recall
                else "drug_shortage"
            ),
            "method": "keyword_rule",
            "confidence": None
        }

    # Abstain when evidence is insufficient or ambiguous.
    return {
        "source_type": "unknown",
        "method": "abstention",
        "confidence": None
    }