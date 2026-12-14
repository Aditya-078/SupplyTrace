import hashlib
import json
import sqlite3
import sys
import time
import traceback
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.reasoning.pipeline import InvestigationPipeline

EVAL = ROOT / "data/evaluation"

BENCHMARK = EVAL / "benchmark.json"
MANIFEST = EVAL / "benchmark_manifest.json"
OUTPUT = EVAL / "benchmark_predictions.json"

DB = ROOT / "data/processed/supplytrace.db"

TOP_K = 5

benchmark = json.loads(
    BENCHMARK.read_text(encoding="utf-8")
)

manifest = json.loads(
    MANIFEST.read_text(encoding="utf-8")
)


# -------------------------------------------------
# VERIFY BENCHMARK INTEGRITY
# -------------------------------------------------

benchmark_hash = hashlib.sha256(
    BENCHMARK.read_bytes()
).hexdigest()

assert benchmark["benchmark_status"] == "frozen"

assert benchmark_hash == manifest[
    "benchmark_sha256"
], "Benchmark has changed since freezing."

assert len(benchmark["queries"]) == 60

print("Benchmark integrity: PASS")


# -------------------------------------------------
# VERIFY CORPUS INTEGRITY
# -------------------------------------------------

conn = sqlite3.connect(DB)

digest = hashlib.sha256()
document_count = 0

for document_id, content_hash in conn.execute("""
    SELECT document_id, content_hash
    FROM documents
    WHERE duplicate_of IS NULL
    ORDER BY document_id
"""):
    digest.update(
        f"{document_id}:{content_hash}\n".encode("utf-8")
    )

    document_count += 1

conn.close()

assert digest.hexdigest() == manifest[
    "corpus_content_sha256"
], "Corpus has changed since benchmark freezing."

assert document_count == manifest["corpus_documents"]

print("Corpus integrity: PASS")
print("Corpus documents:", document_count)


# -------------------------------------------------
# INITIALIZE PIPELINE ONCE
# -------------------------------------------------

print("\nInitializing SupplyTrace...")

start = time.perf_counter()

pipeline = InvestigationPipeline()

initialization_seconds = (
    time.perf_counter() - start
)

print(
    f"Initialization: "
    f"{initialization_seconds:.3f} seconds"
)


# -------------------------------------------------
# EXECUTE BENCHMARK
# -------------------------------------------------

predictions = []

benchmark_start = time.perf_counter()

for index, case in enumerate(
    benchmark["queries"], start=1
):

    start = time.perf_counter()

    try:

        result = pipeline.run(
            case["query"],
            top_k=TOP_K
        )

        elapsed_ms = (
            time.perf_counter() - start
        ) * 1000

        prediction = {
            "id": case["id"],
            "category": case["category"],
            "query": case["query"],
            "execution_success": True,
            "wall_latency_ms": round(elapsed_ms, 4),
            "result": result
        }

        print(
            f"[{index:02d}/60] "
            f"{case['id']} | "
            f"{result.get('route', 'unknown')} | "
            f"{result.get('status', 'unknown')} | "
            f"Sources: "
            f"{len(result.get('sources') or [])} | "
            f"{elapsed_ms:.2f} ms",
            flush=True
        )

    except Exception as exc:

        elapsed_ms = (
            time.perf_counter() - start
        ) * 1000

        prediction = {
            "id": case["id"],
            "category": case["category"],
            "query": case["query"],
            "execution_success": False,
            "wall_latency_ms": round(elapsed_ms, 4),
            "error": str(exc),
            "traceback": traceback.format_exc()
        }

        print(
            f"[{index:02d}/60] "
            f"{case['id']} | ERROR | {exc}",
            flush=True
        )

    predictions.append(prediction)


# -------------------------------------------------
# SAVE RAW PREDICTIONS
# -------------------------------------------------

total_seconds = (
    time.perf_counter() - benchmark_start
)

successful = sum(
    p["execution_success"]
    for p in predictions
)

output = {
    "evaluation_type": "frozen_end_to_end_benchmark",
    "executed_at": datetime.now(
        timezone.utc
    ).isoformat(),
    "benchmark_sha256": benchmark_hash,
    "corpus_content_sha256": digest.hexdigest(),
    "configuration": {
        "top_k": TOP_K,
        "pipeline": "InvestigationPipeline",
        "execution": "sequential",
        "initialization_excluded_from_query_latency": True,
        "warmup_queries": 0
    },
    "initialization_seconds": round(
        initialization_seconds, 4
    ),
    "total_execution_seconds": round(
        total_seconds, 4
    ),
    "total_queries": len(predictions),
    "successful_executions": successful,
    "failed_executions": len(predictions) - successful,
    "predictions": predictions
}

OUTPUT.write_text(
    json.dumps(
        output,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("\n=== BENCHMARK EXECUTION COMPLETE ===")
print("Total queries:", len(predictions))
print("Successful executions:", successful)
print("Failed executions:", len(predictions) - successful)
print(
    "Initialization seconds:",
    round(initialization_seconds, 4)
)
print(
    "Total execution seconds:",
    round(total_seconds, 4)
)
print("Predictions saved:", OUTPUT)
