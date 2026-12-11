
import re
import unicodedata


TOKEN_PATTERN = re.compile(
    r"[a-z0-9]+"
    r"(?:[.\-/][a-z0-9]+)*"
    r"%?"
)


def tokenize(text):

    if not text:
        return []

    # Normalise Unicode characters
    text = unicodedata.normalize("NFKC", text)

    # Normalise common dash variants
    text = text.translate(str.maketrans({
        "–": "-",
        "—": "-",
        "−": "-",
        "‐": "-",
        "‑": "-"
    }))

    # Case-insensitive matching
    text = text.casefold()

    # Extract tokens
    tokens = TOKEN_PATTERN.findall(text)

    return tokens


if __name__ == "__main__":

    examples = [

        "Testosterone 12.5mg pellet",

        "Recall number: D-0232-2019",

        "Package NDC: 69761-112-01",

        "Class II drug recall",

        "Sodium Acetate Injection",

        "Nandrolone Decanoate 300 mg/mL",

        "FDA reported a shortage on 12/07/2026.",

        "Lidocaine Hydrochloride 1%",

        "Which drugs were recalled due to contamination?"

    ]

    print("SUPPLYTRACE TOKENIZER")
    print("=" * 70)

    for example in examples:

        print("\nOriginal:", example)

        print("Tokens:", tokenize(example))
