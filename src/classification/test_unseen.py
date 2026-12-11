
from pathlib import Path
import joblib

MODEL_PATH = Path("models/document_classifier_baseline.joblib")

model = joblib.load(MODEL_PATH)

examples = [
    (
        "drug_recall",
        "A pharmaceutical company withdrew several batches "
        "of blood pressure medicine after metal particles "
        "were discovered in the capsules."
    ),
    (
        "drug_shortage",
        "Hospitals are experiencing limited availability "
        "of an injectable antibiotic because production "
        "cannot meet current demand."
    ),
    (
        "drug_recall",
        "A manufacturer is removing contaminated tablets "
        "from pharmacies due to possible patient safety risks."
    ),
    (
        "drug_shortage",
        "A disruption at a manufacturing facility has "
        "reduced the supply of a critical medication, "
        "leaving healthcare providers unable to obtain "
        "normal quantities."
    ),
    (
        "regulatory_report",
        "This annual report examines national medicine "
        "availability trends, regulatory interventions, "
        "and strategies for strengthening supply chains."
    ),
]

print("UNSEEN DOCUMENT TEST")
print("=" * 60)

for expected, text in examples:
    predicted = model.predict([text])[0]
    probabilities = model.predict_proba([text])[0]
    confidence = max(probabilities)

    print(f"\nText: {text}")
    print(f"Expected:  {expected}")
    print(f"Predicted: {predicted}")
    print(f"Confidence: {confidence:.2%}")

    if expected not in model.classes_:
        print("Note: This category was not included in training.")
