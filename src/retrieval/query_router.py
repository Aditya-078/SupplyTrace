
import re


RECALL_PATTERN = r"\bD-\d{1,4}-\d{4}\b"

NDC_PATTERN = r"\b\d{4,5}-\d{3,4}-\d{1,2}\b"

YEAR_PATTERN = r"\b(?:19|20)\d{2}\b"


def route_query(query):

    text = query.strip().lower()

    recall = re.search(
        RECALL_PATTERN,
        query,
        re.IGNORECASE
    )

    ndc = re.search(NDC_PATTERN, query)

    # Relationship-oriented queries
    if recall:

        if "why" in text or "reason" in text:

            return {
                "route": "relationship",
                "entity": recall.group(),
                "predicate": "HAS_RECALL_REASON"
            }

        if "company" in text or "firm" in text:

            return {
                "route": "relationship",
                "entity": recall.group(),
                "predicate": "RECALLING_FIRM_OF"
            }

    # Exact identifier queries
    if recall or ndc:

        return {
            "route": "bm25",
            "query": (
                recall.group() if recall else ndc.group()
            )
        }

    # Temporal queries
    years = re.findall(YEAR_PATTERN, text)

    if years:

        years = [int(year) for year in years]

        return {
            "route": "temporal",
            "start_year": min(years),
            "end_year": max(years)
        }

    # General natural-language queries
    return {
        "route": "hybrid",
        "query": query
    }


if __name__ == "__main__":

    queries = [
        "D-0232-2019",
        "69761-112-01",
        "Why was D-0232-2019 recalled?",
        "Which company recalled D-0232-2019?",
        "Testosterone recalls between 2018 and 2020",
        "Medicine supply disruption",
        "paracetamol"
    ]

    for query in queries:

        print("\nQuery:", query)
        print("Routing:", route_query(query))
