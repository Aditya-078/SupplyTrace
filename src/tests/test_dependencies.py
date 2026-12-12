import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "extraction")
)


from extract_entities import nlp


sentences = [

    "Pfizer manufactures Lipitor.",

    "Qualgen recalled Testosterone.",

    "Hospira distributes Sodium Acetate Injection.",

    "Breckenridge Pharmaceutical recalled Propranolol Hydrochloride.",

    "Lipitor is manufactured by Pfizer.",

    "Pfizer does not manufacture Testosterone.",

    "Hospira may distribute Sodium Acetate Injection.",

]


for sentence in sentences:

    doc = nlp(sentence)

    print("\nSENTENCE:", sentence)
    print("=" * 90)

    print(
        f"{'TOKEN':<22}"
        f"{'LEMMA':<18}"
        f"{'POS':<12}"
        f"{'DEPENDENCY':<15}"
        f"{'HEAD':<20}"
    )

    print("-" * 90)

    for token in doc:

        print(
            f"{token.text:<22}"
            f"{token.lemma_:<18}"
            f"{token.pos_:<12}"
            f"{token.dep_:<15}"
            f"{token.head.text:<20}"
        )

    print("\nENTITIES:")

    for entity in doc.ents:

        print(
            entity.text,
            "-->",
            entity.label_
        )
