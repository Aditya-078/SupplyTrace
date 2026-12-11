
import re

# Field labels frequently found in FDA API-derived text.
FIELD_LABELS = [
    "Recall number",
    "Event ID",
    "Status",
    "Classification",
    "Product type",
    "Product description",
    "Recalling firm",
    "Reason for recall",
    "Recall initiation date",
    "Center classification date",
    "Report date",
    "Code information",
    "Distribution pattern",
    "Generic name",
    "Package NDC",
    "Presentation",
    "Dosage form",
    "Resolved note",
    "Company name",
    "Therapeutic category",
    "Initial posting date",
    "Change date",
    "Update date",
    "Update type",
    "OpenFDA brand name",
    "OpenFDA manufacturer name",
    "OpenFDA product NDC",
    "OpenFDA product type",
    "OpenFDA route",
    "OpenFDA substance name",
    "OpenFDA application number",
]

pattern = re.compile(
    r"\b(?:" +
    "|".join(re.escape(label) for label in sorted(
        FIELD_LABELS, key=len, reverse=True
    )) +
    r")\s*:",
    flags=re.IGNORECASE,
)

def remove_field_labels(text):
    """Remove common FDA field headings, retaining their values."""
    text = pattern.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()

