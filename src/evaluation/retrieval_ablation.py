import sys
import json
import time
import hashlib
import sqlite3
import statistics
import os

from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.reasoning.pipeline import InvestigationPipeline

EVAL = ROOT / "data/evaluation"

BENCHMARK = EVAL / "benchmark.json"
MANIFEST = EVAL / "benchmark_manifest.json"
OUTPUT = EVAL / "retrieval_ablation_results.json"

DB = os.environ.get(
    "SUPPLYTRACE_DB",
    str(ROOT / "data/processed/supplytrace.db")
)

DEPTHS = [1, 3, 5, 10, 20]
PRIMARY_K = 5
FUSION_DEPTH = 20

CATEGORIES = {
    "exact_lookup",
    "relationship_search",
    "temporal_search",
    "semantic_search"
}

# -------------------------------------------------
# 1. Verify benchmark and corpus integrity
# -------------------------------------------------

benchmark = json.loads(
    BENCHMARK.read_text(encoding="utf-8")
)

manifest = json.loads(
    MANIFEST.read_text(encoding="utf-8")
)

benchmark_hash = hashlib.sha256(
    BENCHMARK.read_bytes()
).hexdigest()

assert benchmark_hash == manifest["benchmark_sha256"]

with sqlite3.connect(DB) as conn:

    corpus = conn.execute("""
        SELECT document_id, content_hash
        FROM documents
        WHERE duplicate_of IS NULL
        ORDER BY document_id
    """).fetchall()

digest = hashlib.sha256()

for doc_id, content_hash in corpus:
    digest.update(
        f"{doc_id}:{content_hash}\n".encode("utf-8")
    )

corpus_hash = digest.hexdigest()

print("Expected corpus hash:", manifest["corpus_content_sha256"])
print("Actual corpus hash:  ", corpus_hash)

assert corpus_hash == manifest["corpus_content_sha256"], (
    "Corpus fingerprint mismatch. Check the original "
    "freeze script's fingerprint serialization."
)

queries = [
    q for q in benchmark["queries"]
    if q["category"] in CATEGORIES
    and q["relevant_document_ids"]
]

assert len(queries) == 40

print("Benchmark integrity: PASS")
print("Corpus integrity: PASS")
print("Selected queries:", len(queries))

# -------------------------------------------------
# 2. Initialize existing retrieval components
# -------------------------------------------------

start = time.perf_counter()

pipeline = InvestigationPipeline()
hybrid = pipeline.search.hybrid

initialization_seconds = time.perf_counter() - start

print(
    "Initialization:",
    round(initialization_seconds, 4),
    "seconds"
)

def synchronize():
    import torch

    if torch.cuda.is_available():
        torch.cuda.synchronize()


def retrieve(method, query, k):

    synchronize()
    start = time.perf_counter()

    if method == "bm25":

        results = hybrid.bm25.search(
            query,
            top_k=k
        )

    elif method == "semantic":

        results, _ = hybrid.semantic.search(
            query,
            top_k=k,
            level="document"
        )

    elif method == "hybrid_rrf":

        results = hybrid.search(
            query,
            top_k=k,
            depth=FUSION_DEPTH
        )

    else:
        raise ValueError(method)

    synchronize()

    latency = (
        time.perf_counter() - start
    ) * 1000

    ids = list(dict.fromkeys(
        result["document_id"]
        for result in results
    ))[:k]

    return ids, latency


METHODS = [
    "bm25",
    "semantic",
    "hybrid_rrf"
]

# Warm up using a non-benchmark query.

for method in METHODS:
    retrieve(method, "Pharmaceutical supply disruptions", 5)

# -------------------------------------------------
# 3. Evaluation metrics
# -------------------------------------------------

def score(ids, relevant, k):

    relevant = set(relevant)
    retrieved = set(ids[:k])

    tp = len(retrieved & relevant)

    precision = tp / k
    recall = tp / len(relevant)

    f1 = (
        2 * precision * recall
        / (precision + recall)
        if precision + recall else 0.0
    )

    rr = next(
        (
            1 / rank
            for rank, doc_id in enumerate(ids[:k], 1)
            if doc_id in relevant
        ),
        0.0
    )

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "hit": int(tp > 0),
        "reciprocal_rank": rr,
        "true_positives": tp
    }


# -------------------------------------------------
# 4. Execute controlled retrieval experiments
# -------------------------------------------------

rows = []

experiment_start = time.perf_counter()

for i, case in enumerate(queries):

    # Rotate execution order to reduce systematic
    # timing bias between retrieval methods.

    order = METHODS[i % 3:] + METHODS[:i % 3]

    for method in order:

        for k in DEPTHS:

            ids, latency = retrieve(
                method,
                case["query"],
                k
            )

            metrics = score(
                ids,
                case["relevant_document_ids"],
                k
            )

            rows.append({
                "id": case["id"],
                "category": case["category"],
                "query": case["query"],
                "method": method,
                "top_k": k,
                "retrieved_document_ids": ids,
                "reference_count": len(
                    case["relevant_document_ids"]
                ),
                "latency_ms": latency,
                **metrics
            })

    print(
        f"[{i+1:02d}/{len(queries)}] "
        f"{case['id']} | {case['category']} | completed"
    )

assert len(rows) == 600

# -------------------------------------------------
# 5. Aggregate results
# -------------------------------------------------

def aggregate(selected):

    mean = lambda key: round(
        statistics.mean(row[key] for row in selected),
        6
    )

    return {
        "queries": len(selected),
        "precision": mean("precision"),
        "recall": mean("recall"),
        "f1": mean("f1"),
        "hit_rate": mean("hit"),
        "mrr": mean("reciprocal_rank"),
        "mean_latency_ms": mean("latency_ms"),
        "median_latency_ms": round(
            statistics.median(
                row["latency_ms"]
                for row in selected
            ),
            6
        )
    }


primary_results = {}
category_results = {}
depth_results = {}

for method in METHODS:

    primary_results[method] = aggregate([
        row for row in rows
        if row["method"] == method
        and row["top_k"] == PRIMARY_K
    ])

    category_results[method] = {}

    for category in sorted(CATEGORIES):

        category_results[method][category] = aggregate([
            row for row in rows
            if row["method"] == method
            and row["category"] == category
            and row["top_k"] == PRIMARY_K
        ])

    depth_results[method] = {}

    for k in DEPTHS:

        depth_results[method][str(k)] = aggregate([
            row for row in rows
            if row["method"] == method
            and row["top_k"] == k
        ])


# -------------------------------------------------
# 6. Save complete reproducible results
# -------------------------------------------------

output = {
    "experiment": "retrieval_component_ablation",
    "benchmark_sha256": benchmark_hash,
    "corpus_content_sha256": corpus_hash,
    "corpus_documents": len(corpus),
    "query_count": len(queries),
    "retrieval_executions": len(rows),
    "primary_k": PRIMARY_K,
    "fusion_depth": FUSION_DEPTH,
    "retrieval_depths": DEPTHS,
    "initialization_seconds": initialization_seconds,
    "experiment_seconds": (
        time.perf_counter() - experiment_start
    ),
    "primary_results": primary_results,
    "category_results": category_results,
    "depth_results": depth_results,
    "per_query": rows,
    "limitations": [
        "Retrieval subsystem evaluated without adaptive routing.",
        "Multi-step and negative queries excluded.",
        "Document-level relevance, not passage-level relevance.",
        "Temporal reference sets can exceed retrieval depth.",
        "One timed execution per query-method-depth combination.",
        "Hybrid timing includes fusion and document loading.",
        "Depth sweep is diagnostic and does not retune the frozen system."
    ]
}

OUTPUT.write_text(
    json.dumps(output, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

# -------------------------------------------------
# 7. Print results
# -------------------------------------------------

print("\n=== PRIMARY ABLATION RESULTS: K=5 ===")

for method, metrics in primary_results.items():

    print(f"\n{method.upper()}")

    for key, value in metrics.items():
        print(f"  {key}: {value}")

print("\n=== CATEGORY COMPARISON: K=5 ===")

for category in sorted(CATEGORIES):

    print(f"\n{category}")

    for method in METHODS:

        m = category_results[method][category]

        print(
            f"  {method:12s} | "
            f"P={m['precision']:.4f} | "
            f"R={m['recall']:.4f} | "
            f"F1={m['f1']:.4f} | "
            f"MRR={m['mrr']:.4f}"
        )

print("\n=== RETRIEVAL DEPTH EXPERIMENT ===")

for method in METHODS:

    print(f"\n{method.upper()}")

    for k in DEPTHS:

        m = depth_results[method][str(k)]

        print(
            f"  K={k:2d} | "
            f"P={m['precision']:.4f} | "
            f"R={m['recall']:.4f} | "
            f"F1={m['f1']:.4f} | "
            f"Latency={m['mean_latency_ms']:.2f} ms"
        )

print("\n=== EXPERIMENT COMPLETE ===")
print("Queries:", len(queries))
print("Retrieval executions:", len(rows))
print("Runtime:", round(output["experiment_seconds"], 2), "s")
print("Saved:", OUTPUT)
