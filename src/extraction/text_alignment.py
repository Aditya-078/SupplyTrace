import re


def find_text_span(document_text, target_text):

    if not target_text or not target_text.strip():
        return None

    # Approach 1: Exact matching
    start = document_text.find(target_text)

    if start >= 0:
        return start, start + len(target_text)

    # Approach 2: Flexible whitespace matching
    tokens = target_text.split()

    pattern = r"\s+".join(
        re.escape(token) for token in tokens
    )

    match = re.search(
        pattern,
        document_text,
        flags=re.IGNORECASE
    )

    if match:
        return match.start(), match.end()

    return None


if __name__ == "__main__":

    document = "Product description: Testosterone 12.5mg pellet"

    target = "Testosterone   12.5mg\npellet"

    span = find_text_span(document, target)

    print("Original target:", repr(target))
    print("Located span:", span)

    if span:

        start, end = span

        print("Recovered text:", document[start:end])