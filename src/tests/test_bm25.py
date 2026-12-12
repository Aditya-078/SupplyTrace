import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "retrieval"))

from bm25 import BM25


documents = [

    (
        "D1",
        "Testosterone was recalled due to contamination."
    ),

    (
        "D2",
        "Testosterone injection is currently in shortage."
    ),

    (
        "D3",
        "Insulin was recalled due to sterility concerns."
    ),

    (
        "D4",
        "The FDA published its annual drug shortage report."
    ),

    (
        "D5",
        "Recall D-0232-2019 affects Testosterone "
        "12.5mg pellets."
    ),

    (
        "D6",
        "Package NDC 69761-112-01 was affected "
        "by a drug recall."
    )

]


document_lookup = dict(documents)


bm25 = BM25(k1=1.5, b=0.75)

bm25.fit(documents)


print("BM25 RETRIEVAL TEST")
print("=" * 70)


print("\nINDEX STATISTICS")
print("-" * 70)

for key, value in bm25.statistics().items():

    print(f"{key}: {value}")


queries = [

    "Testosterone contamination",

    "Insulin sterility",

    "drug shortage",

    "D-0232-2019",

    "69761-112-01",

    "Nandrolone",

    ""

]


for query in queries:

    print("\nQUERY:", repr(query))
    print("-" * 70)

    results = bm25.search(query, top_k=3)

    if not results:

        print("No matching documents found.")

        continue

    for rank, result in enumerate(results, start=1):

        document_id = result["document_id"]

        print(
            f"Rank {rank} | "
            f"{document_id} | "
            f"Score: {result['score']:.4f}"
        )

        print(document_lookup[document_id])
