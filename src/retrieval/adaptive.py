import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2])
)

from src.intent.classifier import IntentClassifier
from src.reasoning.investigator import (
    investigate,
    decompose_query
)

import sys
from pathlib import Path

retrieval_dir = str(Path(__file__).resolve().parent)

if retrieval_dir not in sys.path:
    sys.path.insert(0, retrieval_dir)

from hybrid import HybridSearch
from bm25 import get_document
from structured import search_relationships, search_temporal

import re


RECALL_PATTERN = r"\bD-\d{1,4}-\d{4}\b"

NDC_PATTERN = r"\b\d{4,5}-\d{3,4}-\d{1,2}\b"

YEAR_PATTERN = r"\b(?:19|20)\d{2}\b"



def extract_temporal_constraints(query):
    text = query.strip().lower()

    # Identifier years are not temporal constraints.
    text = re.sub(RECALL_PATTERN, "", text, flags=re.IGNORECASE)
    text = re.sub(NDC_PATTERN, "", text)

    years = [
        int(year)
        for year in re.findall(YEAR_PATTERN, text)
    ]

    if not years:
        return None

    # Identify the requested document source.
    recall = bool(re.search(
        r"\brecall(?:s|ed)?\b", text
    ))

    shortage = bool(re.search(
        r"\bshortages?\b", text
    ))

    if recall and shortage:
        return None

    if recall:
        source_type = "drug_recall"
    elif shortage:
        source_type = "drug_shortage"
    else:
        return None

    # Require explicit temporal language.
    if not re.search(
        r"\b(?:in|during|between|from|published|"
        r"reported|issued)\s+(?:19|20)\d{2}\b",
        text
    ):
        return None

    # Remove dates and question scaffolding.
    keyword = re.sub(YEAR_PATTERN, "", text)

    keyword = re.sub(
        r"\b(?:what|which|was|were|is|are|"
        r"find|show|me|list|retrieve|get|"
        r"search|display|fda|all|"
        r"recall|recalls|recalled|"
        r"shortage|shortages|notices?|"
        r"records?|documents?|published|issued|"
        r"reported|occurred|between|from|to|and|"
        r"in|during|the|of|for)\b",
        "",
        keyword
    )

    keyword = " ".join(
        keyword.strip(" ?.,").split()
    )

    # Generic nouns do not identify a specific drug.
    if keyword in {
        "drug", "drugs",
        "medicine", "medicines",
        "product", "products",
        "pharmaceutical", "pharmaceuticals"
    }:
        keyword = ""

    return {
        "start_year": min(years),
        "end_year": max(years),
        "source_type": source_type,
        "keyword": keyword
    }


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



def intelligent_route(query, classifier):

    plan = decompose_query(query)

    if plan is not None:
        return {
            "intent": "multi_step",
            "confidence": None,
            "method": "investigation_rule",
            "query": query,
            "route": "multi_step"
        }


    prediction = classifier.predict(query)

    intent = prediction["intent"]

    routing = {
        "intent": intent,
        "confidence": prediction["confidence"],
        "method": prediction["method"],
        "query": query,
    }

    text = query.strip().lower()

    recall = re.search(
        RECALL_PATTERN,
        query,
        re.IGNORECASE
    )

    ndc = re.search(NDC_PATTERN, query)

    # Preserve complex investigation requests.
    if intent == "multi_step":

        routing["route"] = "multi_step"
        return routing

    # Explicit recall attribute requests.
    if recall:

        predicates = [
            (r"\b(?:why|reason|cause)\b",
             "HAS_RECALL_REASON"),

            (r"\b(?:classification|class)\b",
             "HAS_RECALL_CLASS"),

            (r"\b(?:company|firm)\b",
             "RECALLING_FIRM_OF"),

            (r"\b(?:status)\b",
             "HAS_STATUS"),

            (r"\b(?:which drug|what drug)\b",
             "AFFECTS_DRUG"),
        ]

        for pattern, predicate in predicates:

            if re.search(pattern, text):

                routing.update({
                    "intent": "relationship_search",
                    "route": "relationship",
                    "entity": recall.group(),
                    "predicate": predicate,
                    "method": "structured_rule",
                    "confidence": None,
                })

                return routing

    # Domain-specific definition questions.
    if (
        re.search(
            r"\b(?:what is|what are|define|definition of|explain)\b",
            text
        )
        and re.search(
            r"\b(?:drug shortages?|drug recalls?|meaningful disruption|"
            r"pharmaceutical shortages?|recall classification)\b",
            text
        )
    ):

        routing.update({
            "intent": "semantic_search",
            "route": "hybrid",
            "method": "domain_definition_rule",
            "confidence": None
        })

        return routing

    # Explicit temporal record constraints take
    # priority over statistical intent classification.
    if not recall and not ndc:

        temporal = extract_temporal_constraints(query)

        if temporal is not None:

            routing.update(temporal)

            routing.update({
                "intent": "temporal_search",
                "route": "temporal",
                "method": "explicit_temporal_rule",
                "confidence": None
            })

            return routing

    if intent == "unsupported":

        routing["route"] = "unsupported"
        return routing

    if intent == "exact_lookup" and (recall or ndc):

        routing.update({
            "route": "bm25",
            "query": (
                recall.group() if recall else ndc.group()
            ),
        })

        return routing

    if intent == "temporal_search":

        # Remove identifiers before extracting years.
        date_text = re.sub(
            RECALL_PATTERN,
            "",
            query,
            flags=re.IGNORECASE
        )

        years = [
            int(year)
            for year in re.findall(
                YEAR_PATTERN, date_text
            )
        ]

        if years:

            routing.update({
                "route": "temporal",
                "start_year": min(years),
                "end_year": max(years),
            })

            return routing

    # Use hybrid retrieval when structured parameters
    # cannot yet be reliably extracted.
    routing["route"] = "hybrid"

    return routing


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
        self.classifier = IntentClassifier()
        self.last_routing = None
        self.last_investigation = None

    def search(self, query, top_k=5):

        routing = intelligent_route(
            query, self.classifier
        )

        self.last_routing = routing

        route = routing["route"]

        self.last_investigation = None

        if route == "unsupported":
            return route, []

        if route == "multi_step":

            self.last_investigation = investigate(query)

            documents = {}

            for step in self.last_investigation["steps"]:

                for evidence in step["evidence"]:

                    document_id = evidence["document_id"]

                    if document_id not in documents:

                        document = dict(
                            get_document(document_id)
                        )

                        documents[document_id] = document

            return route, list(documents.values())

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
                r"\b(?:find|show|me|list|retrieve|get|"
                r"search|display|fda|recalls?|"
                r"shortages?|notices?|records?|"
                r"documents?|published|issued|"
                r"reported|between|from|to|and|"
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

            # Reuse the same constraints established
            # during routing.
            if "keyword" in routing:
                keyword = routing["keyword"]
                source_type = routing["source_type"]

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
