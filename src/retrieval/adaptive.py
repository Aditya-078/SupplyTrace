from hybrid import HybridSearch
from bm25 import get_document
from structured import search_relationships, search_temporal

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


def router_demo():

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


import re
import time



class AdaptiveSearch:

    def __init__(self):

        self.hybrid = HybridSearch()

    def search(self, query, top_k=5):

        routing = route_query(query)
        route = routing["route"]

        if route == "bm25":

            matches = self.hybrid.bm25.search(
                routing["query"],
                top_k=top_k
            )

            results = []

            for match in matches:

                document = dict(
                    get_document(match["document_id"])
                )

                document["score"] = match["score"]
                results.append(document)

        elif route == "relationship":

            results = search_relationships(
                routing["entity"],
                predicate=routing["predicate"],
                top_k=top_k
            )

        elif route == "temporal":

            # Remove dates and common query words.
            keyword = re.sub(
                r"\b(?:19|20)\d{2}\b",
                "",
                query
            )

            keyword = re.sub(
                r"\b(?:find|show|me|list|recalls?|"
                r"shortages?|between|from|to|and|"
                r"in|during|the|of|for)\b",
                "",
                keyword,
                flags=re.IGNORECASE
            )

            keyword = " ".join(
                keyword.strip(" ?.,").split()
            )

            source_type = None

            if "recall" in query.lower():
                source_type = "drug_recall"

            elif "shortage" in query.lower():
                source_type = "drug_shortage"

            results = search_temporal(
                keyword,
                routing["start_year"],
                routing["end_year"],
                source_type=source_type,
                top_k=top_k
            )

        else:

            results = self.hybrid.search(
                query,
                top_k=top_k
            )

        return route, results


def main():

    engine = AdaptiveSearch()

    print("\nSUPPLYTRACE ADAPTIVE SEARCH")
    print("=" * 60)
    print("Type 'exit' to quit.")

    while True:

        query = input("\nQuery: ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        start = time.perf_counter()

        route, results = engine.search(
            query,
            top_k=3
        )

        elapsed = (time.perf_counter() - start) * 1000

        print("\nSelected route:", route.upper())
        print("Returned results:", len(results))
        print(f"Search time: {elapsed:.2f} ms")

        if not results:
            print("No matching evidence found.")

        for rank, result in enumerate(results, 1):

            print("\n" + "-" * 60)
            print("Rank:", rank)
            print("Document ID:", result["document_id"])

            if route == "relationship":

                print(
                    result["subject_text"],
                    "--" + result["predicate"] + "-->",
                    result["object_text"]
                )

                print("Evidence:", result["evidence_text"])

            else:

                print("Title:", result["title"])
                print("Published at:", result["published_at"])
                print("Evidence:", result["text"][:600])

            print("Source:", result["source_type"])
            print("Source URL:", result["source_url"])


if __name__ == "__main__":
    main()
