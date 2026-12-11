
import json
import re
from pathlib import Path

import spacy


DICTIONARY_PATH = Path(
    "data/processed/drug_dictionary.json"
)

# Load the pretrained English NLP model.
nlp = spacy.load("en_core_web_sm")

# Load pharmaceutical dictionary.
with open(DICTIONARY_PATH, encoding="utf-8") as file:
    drug_names = json.load(file)
    
    COMPANY_DICTIONARY_PATH = Path(
    "data/processed/company_dictionary.json"
    )

with open(COMPANY_DICTIONARY_PATH, encoding="utf-8") as file:
    company_names = json.load(file)

# Add custom rules after pretrained NER.
# Dictionary matches can override incorrect spaCy labels.
ruler = nlp.add_pipe(
    "entity_ruler",
    after="ner",
    config={
        "overwrite_ents": True,
        "phrase_matcher_attr": "LOWER",
    },
)

patterns = [
    {
        "label": "DRUG",
        "pattern": name,
        "id": "drug_dictionary",
    }
    for name in drug_names
]

patterns.extend([
    {
        "label": "ORG",
        "pattern": name,
        "id": "company_dictionary",
    }
    for name in company_names
])

ruler.add_patterns(patterns)

# Pharmaceutical-domain regular expressions.
REGEX_PATTERNS = {
    "NDC": (
        r"\b(?:\d{4}-\d{4}-\d{2}"
        r"|\d{5}-\d{3}-\d{2}"
        r"|\d{5}-\d{4}-\d{1,2})\b"
    ),

    "DOSAGE": (
    r"(?<![\w.])"
    r"(?:\d+(?:\.\d+)?|\.\d+)"
    r"\s*(?:mcg|µg|μg|mg|mEq|mmol|g|mL|L|IU|units?|%)"
    r"(?:\s*/\s*"
    r"(?:(?:\d+(?:\.\d+)?|\.\d+)\s*)?"
    r"(?:mL|L|mcg|mg|g|kg|h|hr|hours?|min))?"
    r"(?!\w)"
    ),

    "RECALL_CLASS": (
        r"\bClass\s+(?:III|II|I)\b"
    ),

    "RECALL_NUMBER": (
    r"\bD-\d{1,4}-\d{4}\b"
   ),
    "DATE": (
    r"\b(?:19|20)\d{2}"
    r"(?:0[1-9]|1[0-2])"
    r"(?:0[1-9]|[12]\d|3[01])\b"
    r"|\b(?:0?[1-9]|1[0-2])/"
    r"(?:0?[1-9]|[12]\d|3[01])/"
    r"(?:19|20)\d{2}\b"
),
}


def extract_entities(text):
    """Extract general and pharmaceutical entities."""

    doc = nlp(text)
    entities = []

    # Extract entities using spaCy and the dictionary.
    for ent in doc.ents:
        entities.append({
            "text": ent.text,
            "label": ent.label_,
            "start": ent.start_char,
            "end": ent.end_char,
            "method": (
            "dictionary"
            if ent.ent_id_ in (
                "drug_dictionary",
                "company_dictionary",
            )
             else "spacy"
),
        })

    # Extract pharmaceutical patterns.
    for label, pattern in REGEX_PATTERNS.items():
        for match in re.finditer(
            pattern, text, flags=re.IGNORECASE
        ):
            entities.append({
                "text": match.group(),
                "label": label,
                "start": match.start(),
                "end": match.end(),
                "method": "regex",
            })

    # Prioritise domain-specific entities over general NER.
    priority = {
        "regex": 3,
        "dictionary": 2,
        "spacy": 1,
    }

    entities.sort(
        key=lambda e: (
            -priority[e["method"]],
            -(e["end"] - e["start"]),
            e["start"],
        )
    )

    # Resolve overlapping entity spans.
    selected = []

    for entity in entities:
        overlaps = any(
            entity["start"] < existing["end"]
            and entity["end"] > existing["start"]
            for existing in selected
        )

        if not overlaps:
            selected.append(entity)

    return sorted(
        selected,
        key=lambda e: e["start"],
    )


if __name__ == "__main__":

    examples = [
        (
            "Breckenridge Pharmaceutical recalled "
            "Propranolol Hydrochloride 60 mg capsules "
            "in November 2026."
        ),
        (
            "Rubicon Research Private Limited reported "
            "availability of Clonazepam Tablet 2 mg "
            "with NDC 72888-154-01."
        ),
        (
            "The FDA classified recall D-0194-2027 "
            "as Class II."
        ),
    ]

    print("HYBRID ENTITY EXTRACTION")
    print("=" * 65)

    for text in examples:
        print("\nDOCUMENT:", text)
        print("\nEXTRACTED ENTITIES:")

        for entity in extract_entities(text):
            print(
                f"{entity['text']:35s} "
                f"{entity['label']:18s} "
                f"{entity['method']}"
            )
