import json
import sqlite3
import time
import os

from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

from src.ui.evaluation import (
    render_intent_evaluation,
    render_verification_evaluation,
    render_nli_evaluation,
    render_association_evaluation,
    render_conflict_evaluation
)

from src.ui.evidence import render_evidence

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "data/evaluation"
INTENT = ROOT / "data/intent"

DB = os.environ.get(
    "SUPPLYTRACE_DB",
    str(ROOT / "data/processed/supplytrace.db")
)

METHOD_NAMES = {
    "bm25": "BM25",
    "semantic": "Semantic",
    "hybrid_rrf": "Hybrid RRF"
}

COLORS = {
    "BM25": "#38BDF8",
    "Semantic": "#2DD4BF",
    "Hybrid RRF": "#A78BFA",
    "correct": "#22C55E",
    "partial": "#F59E0B",
    "incorrect": "#EF4444"
}


# ==================================================
# SHARED UTILITIES
# ==================================================

@st.cache_data(show_spinner=False)
def read_json_cached(path, modified):
    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def read_json(path):

    path = Path(path)

    if not path.exists():
        return None

    try:
        return read_json_cached(
            str(path),
            path.stat().st_mtime_ns
        )

    except Exception as exc:
        st.warning(f"Cannot read {path.name}: {exc}")
        return None


def pct(value):
    return "N/A" if value is None else f"{value:.2%}"


def number(value):
    return "N/A" if value is None else f"{value:,.2f}"


def human(value):
    return str(value).replace("_", " ").title()


def show_chart(fig, height=420):

    if st.session_state.get("master_presentation"):
        height = max(height, 560)

    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=55, b=20),
        legend_title_text="",
        font=dict(
            size=16 if st.session_state.get(
                "master_presentation"
            ) else 13
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


def show_table(df):

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


def download_table(df, filename, key):

    st.download_button(
        "Download table as CSV",
        df.to_csv(index=False),
        file_name=filename,
        mime="text/csv",
        key=key
    )


def limitations(data):

    if isinstance(data, dict) and data.get("limitations"):

        with st.expander("Experimental limitations"):

            for item in data["limitations"]:
                st.write("-", item)


@st.cache_data(show_spinner=False)
def database_profile(db_path, modified):

    result = {}

    with sqlite3.connect(db_path) as conn:

        conn.execute("PRAGMA query_only = ON")

        for table in [
            "documents",
            "entities",
            "relationships",
            "chunks"
        ]:

            result[table] = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

        result["unique_documents"] = conn.execute("""
            SELECT COUNT(*)
            FROM documents
            WHERE duplicate_of IS NULL
        """).fetchone()[0]

        result["sources"] = pd.read_sql_query("""
            SELECT source_type AS Source,
                   COUNT(*) AS Documents
            FROM documents
            WHERE duplicate_of IS NULL
            GROUP BY source_type
            ORDER BY Documents DESC
        """, conn)

        result["formats"] = pd.read_sql_query("""
            SELECT file_format AS Format,
                   COUNT(*) AS Documents
            FROM documents
            WHERE duplicate_of IS NULL
            GROUP BY file_format
        """, conn)

        result["predicates"] = pd.read_sql_query("""
            SELECT predicate AS Relationship,
                   COUNT(*) AS Count
            FROM relationships
            GROUP BY predicate
            ORDER BY Count DESC
        """, conn)

        result["relationship_methods"] = pd.read_sql_query("""
            SELECT extraction_method AS Method,
                   COUNT(*) AS Count
            FROM relationships
            GROUP BY extraction_method
        """, conn)

        result["years"] = pd.read_sql_query("""
            SELECT substr(published_at, 1, 4) AS Year,
                   source_type AS Source,
                   COUNT(*) AS Documents
            FROM documents
            WHERE duplicate_of IS NULL
              AND published_at IS NOT NULL
              AND published_at != ''
            GROUP BY Year, Source
            ORDER BY Year
        """, conn)

        result["missing_dates"] = conn.execute("""
            SELECT COUNT(*)
            FROM documents
            WHERE duplicate_of IS NULL
              AND (
                  published_at IS NULL
                  OR published_at = ''
              )
        """).fetchone()[0]

        result["chunk_stats"] = pd.read_sql_query("""
            SELECT chunk_size AS ChunkSize,
                   chunk_overlap AS Overlap,
                   COUNT(*) AS Chunks,
                   AVG(token_count) AS AverageTokens,
                   MAX(token_count) AS MaximumTokens
            FROM chunks
            GROUP BY chunk_size, chunk_overlap
        """, conn)

        # Discover entity schema instead of assuming
        # exact column names.

        columns = {
            row[1] for row in conn.execute(
                "PRAGMA table_info(entities)"
            )
        }

        for candidate in ["entity_type", "label", "type"]:

            if candidate in columns:

                result["entity_types"] = pd.read_sql_query(
                    f"""
                    SELECT {candidate} AS Entity,
                           COUNT(*) AS Count
                    FROM entities
                    GROUP BY {candidate}
                    ORDER BY Count DESC
                    """,
                    conn
                )

                break

        for candidate in [
            "extraction_method",
            "method",
            "source"
        ]:

            if candidate in columns:

                result["entity_methods"] = pd.read_sql_query(
                    f"""
                    SELECT {candidate} AS Method,
                           COUNT(*) AS Count
                    FROM entities
                    GROUP BY {candidate}
                    ORDER BY Count DESC
                    """,
                    conn
                )

                break

    return result


def get_profile():

    path = Path(DB)

    if not path.exists():
        st.error("Production database unavailable.")
        return None

    try:
        return database_profile(
            str(path),
            path.stat().st_mtime_ns
        )

    except Exception as exc:
        st.error(f"Database statistics unavailable: {exc}")
        return None


# ==================================================
# 1. EXECUTIVE OVERVIEW
# ==================================================

def render_overview():

    st.header("Research overview")
    st.caption("Live corpus statistics and recorded evaluation")

    profile = get_profile()

    if profile:

        cols = st.columns(4)

        cols[0].metric(
            "Unique documents",
            f"{profile['unique_documents']:,}"
        )

        cols[1].metric(
            "Indexed chunks",
            f"{profile['chunks']:,}"
        )

        cols[2].metric(
            "Extracted entities",
            f"{profile['entities']:,}"
        )

        cols[3].metric(
            "Relationships",
            f"{profile['relationships']:,}"
        )

    data = read_json(EVAL / "independent_results.json")

    if data:

        overall = data["overall"]

        st.subheader("Frozen benchmark performance")

        cols = st.columns(4)

        cols[0].metric(
            "Benchmark queries",
            overall["queries"]
        )

        cols[1].metric(
            "Strict answer accuracy",
            pct(overall.get("strict_answer_accuracy"))
        )

        cols[2].metric(
            "Partial-credit score",
            pct(overall.get("partial_credit_answer_score"))
        )

        cols[3].metric(
            "Routing accuracy",
            pct(overall.get("routing_accuracy"))
        )

        cols = st.columns(4)

        cols[0].metric(
            "Execution success",
            pct(overall.get("execution_success_rate"))
        )

        cols[1].metric(
            "Evidence macro F1",
            pct(overall.get("macro_evidence_f1"))
        )

        cols[2].metric(
            "Strict abstention",
            pct(overall.get("strict_abstention_accuracy"))
        )

        cols[3].metric(
            "Mean latency",
            number(overall.get("mean_latency_ms")) + " ms"
        )

    st.subheader("System architecture")

    st.graphviz_chart("""
        digraph SupplyTrace {
            rankdir=TB;
            node [
                shape=box,
                style="rounded,filled",
                color="#64748B",
                fillcolor="#172554",
                fontcolor="white",
                fontname="Arial"
            ];
            edge [color="#64748B"];

            A [label="Multi-source document ingestion"];
            B [label="Deduplication and preprocessing"];
            C [label="NER and relationship extraction"];
            D [label="SQLite corpus and chunk index"];
            E [label="User investigation query"];
            F [label="Fine-tuned DistilBERT + routing rules"];
            G [label="BM25"];
            H [label="Semantic + RRF"];
            I [label="Structured retrieval"];
            J [label="Multi-step investigation"];
            K [label="Evidence synthesis and verification"];
            L [label="Facts, sources, conflicts, uncertainty"];

            A -> B -> C -> D;
            E -> F;
            F -> G;
            F -> H;
            F -> I;
            F -> J;
            D -> G [style=dashed];
            D -> H [style=dashed];
            D -> I [style=dashed];
            D -> J [style=dashed];
            G -> K;
            H -> K;
            I -> K;
            J -> K;
            K -> L;
        }
    """)

    st.subheader("Engineering decisions")

    decisions = [
        ["Ingestion", "Format-aware parsers",
         "Preserve original source records and provenance"],
        ["Lexical retrieval", "BM25 from scratch",
         "Preserve exact regulatory identifiers"],
        ["Semantic retrieval", "MiniLM embeddings",
         "Capture contextual similarity"],
        ["Hybrid retrieval", "Reciprocal Rank Fusion",
         "Combine ranks without score calibration"],
        ["Intent classification", "Fine-tuned DistilBERT",
         "Select retrieval strategy"],
        ["Relationships", "Metadata and extraction rules",
         "Traceable structured evidence"],
        ["Verification", "Source checks and NLI",
         "Distinguish support from unverified claims"],
        ["Answer synthesis", "Extractive and structured",
         "Reduce unsupported generated statements"]
    ]

    show_table(pd.DataFrame(
        decisions,
        columns=["Component", "Implementation", "Rationale"]
    ))

    st.info(
        "Intent classification accuracy, development test "
        "results and end-to-end benchmark accuracy are "
        "different measurements."
    )


# ==================================================
# 2. DATA INTELLIGENCE
# ==================================================

def render_data_intelligence():

    st.header("Data intelligence")
    st.caption("Live, read-only database analysis")

    data = get_profile()

    if not data:
        return

    cols = st.columns(4)

    cols[0].metric("Total records", f"{data['documents']:,}")

    cols[1].metric(
        "Unique records",
        f"{data['unique_documents']:,}"
    )

    cols[2].metric(
        "Exact duplicates",
        data["documents"] - data["unique_documents"]
    )

    cols[3].metric(
        "Missing publication dates",
        data["missing_dates"]
    )

    left, right = st.columns(2)

    with left:

        show_chart(px.pie(
            data["sources"],
            names="Source",
            values="Documents",
            hole=0.55,
            title="Document source types"
        ))

    with right:

        show_chart(px.bar(
            data["formats"],
            x="Format",
            y="Documents",
            color="Format",
            title="Physical file formats"
        ))

    show_chart(px.bar(
        data["years"],
        x="Year",
        y="Documents",
        color="Source",
        title="Document publication/update years"
    ))

    st.caption(
        "Dates represent stored publication or update dates, "
        "not necessarily original event dates."
    )

    if "entity_types" in data:

        st.subheader("Entity extraction")

        show_chart(px.bar(
            data["entity_types"],
            x="Count",
            y="Entity",
            orientation="h",
            title="Extracted entity distribution"
        ))

    if "entity_methods" in data:

        show_chart(px.pie(
            data["entity_methods"],
            names="Method",
            values="Count",
            hole=0.45,
            title="Entity extraction methods"
        ))

    st.subheader("Relationship extraction")

    show_chart(px.bar(
        data["predicates"],
        x="Count",
        y="Relationship",
        orientation="h",
        title="Relationship predicate distribution"
    ), height=500)

    show_chart(px.pie(
        data["relationship_methods"],
        names="Method",
        values="Count",
        hole=0.45,
        title="Relationship extraction methods"
    ))

    st.subheader("Chunk configuration")
    show_table(data["chunk_stats"].round(2))

    st.warning(
        "Extraction counts measure coverage, not independently "
        "annotated entity or relationship accuracy."
    )


# ==================================================
# 3. CLASSIFICATION LABORATORY
# ==================================================

def render_classification():

    st.header("Classification research laboratory")

    render_intent_evaluation()

    baseline = read_json(
        INTENT / "baseline_results.json"
    )

    transformer = read_json(
        INTENT / "transformer_results.json"
    )

    if baseline and transformer:

        st.subheader("Training and resource trade-offs")

        rows = []

        for model in [baseline, transformer]:

            rows.append({
                "Model": model["model"],
                "Validation accuracy (%)":
                    model["accuracy"] * 100,
                "Validation F1 (%)":
                    model["macro_f1"] * 100,
                "Training seconds":
                    model["training_seconds"],
                "Model size (MiB)":
                    model["model_size_bytes"] / 1024**2
            })

        df = pd.DataFrame(rows)

        show_table(df.round(4))

        metric = st.selectbox(
            "Compare training metric",
            list(df.columns[1:]),
            key="master_training_metric"
        )

        show_chart(px.bar(
            df,
            x="Model",
            y=metric,
            color="Model",
            text_auto=".3f"
        ))

        st.caption(
            "Validation results are separate from the "
            "held-out test comparison above."
        )

        history = pd.DataFrame(
            transformer.get("training_history", [])
        )

        if not history.empty:

            st.subheader("Transformer learning curves")

            show_chart(px.line(
                history,
                x="epoch",
                y=["train_loss", "validation_loss"],
                markers=True,
                title="Training versus validation loss"
            ))

            show_chart(px.line(
                history,
                x="epoch",
                y=[
                    "validation_accuracy",
                    "validation_macro_f1"
                ],
                markers=True,
                title="Validation performance by epoch"
            ))

            st.write(
                "Selected epoch:",
                transformer.get("best_epoch")
            )

            st.metric(
                "Peak allocated GPU memory",
                number(transformer.get(
                    "peak_gpu_allocated_gib"
                )) + " GiB"
            )

    data = read_json(INTENT / "test_comparison.json")

    if data:

        with st.expander("Inspect classifier errors"):

            names = [
                model["model"]
                for model in data["models"]
            ]

            name = st.selectbox(
                "Model errors",
                names,
                key="master_classifier_errors"
            )

            model = next(
                m for m in data["models"]
                if m["model"] == name
            )

            errors = model.get("misclassifications", [])

            if errors:
                show_table(pd.DataFrame(errors))
            else:
                st.write("No stored misclassifications.")


# ==================================================
# 4. RETRIEVAL PERFORMANCE LABORATORY
# ==================================================

def render_retrieval_performance():

    st.header("Retrieval performance laboratory")
    st.caption("Recorded measurements — not simulations")

    data = read_json(
        EVAL / "retrieval_ablation_results.json"
    )

    if not data:
        st.warning("Retrieval experiment file unavailable.")
        return

    cols = st.columns(3)

    cols[0].metric("Queries", data["query_count"])

    cols[1].metric(
        "Retrieval executions",
        data["retrieval_executions"]
    )

    cols[2].metric(
        "Experiment runtime",
        f"{data['experiment_seconds']:.2f} s"
    )

    df = pd.DataFrame(data["per_query"])

    df["Algorithm"] = df["method"].map(METHOD_NAMES)

    cols = st.columns(3)

    k = cols[0].select_slider(
        "Retrieval depth K",
        options=data["retrieval_depths"],
        value=data["primary_k"],
        key="master_ablation_k"
    )

    methods = cols[1].multiselect(
        "Algorithms",
        list(METHOD_NAMES.values()),
        default=list(METHOD_NAMES.values()),
        key="master_ablation_methods"
    )

    categories = cols[2].multiselect(
        "Query categories",
        sorted(df["category"].unique()),
        default=sorted(df["category"].unique()),
        key="master_ablation_categories"
    )

    selected = df[
        (df["top_k"] == k)
        & df["Algorithm"].isin(methods)
        & df["category"].isin(categories)
    ].copy()

    if selected.empty:
        st.warning("Select at least one method and category.")
        return

    metrics = [
        "precision",
        "recall",
        "f1",
        "hit",
        "reciprocal_rank",
        "latency_ms"
    ]

    aggregate = selected.groupby(
        "Algorithm",
        as_index=False
    )[metrics].mean()

    chart_df = aggregate.copy()

    for metric in [
        "precision", "recall", "f1", "hit"
    ]:
        chart_df[metric] *= 100

    chart_df = chart_df.rename(columns={
        "precision": "Precision (%)",
        "recall": "Recall (%)",
        "f1": "F1 (%)",
        "hit": "Hit rate (%)",
        "reciprocal_rank": "MRR",
        "latency_ms": "Mean latency (ms)"
    })

    show_table(chart_df.round(4))

    show_chart(px.bar(
        chart_df,
        x="Algorithm",
        y=[
            "Precision (%)",
            "Recall (%)",
            "F1 (%)",
            "Hit rate (%)"
        ],
        barmode="group",
        title=f"Retrieval effectiveness at K={k}"
    ))

    show_chart(px.box(
        selected,
        x="Algorithm",
        y="latency_ms",
        color="Algorithm",
        color_discrete_map=COLORS,
        points="outliers",
        title="Measured latency distribution"
    ))

    st.subheader("Retrieval depth sensitivity")

    metric = st.selectbox(
        "Depth comparison metric",
        metrics,
        index=1,
        key="master_depth_metric"
    )

    depth_df = df[
        df["Algorithm"].isin(methods)
        & df["category"].isin(categories)
    ].groupby(
        ["Algorithm", "top_k"],
        as_index=False
    )[metric].mean()

    show_chart(px.line(
        depth_df,
        x="top_k",
        y=metric,
        color="Algorithm",
        color_discrete_map=COLORS,
        markers=True,
        title=f"{human(metric)} versus retrieval depth"
    ))

    st.subheader("Category-specific performance")

    category_df = selected.groupby(
        ["category", "Algorithm"],
        as_index=False
    )[metric].mean()

    show_chart(px.bar(
        category_df,
        x="category",
        y=metric,
        color="Algorithm",
        color_discrete_map=COLORS,
        barmode="group"
    ))

    st.subheader("Individual retrieval experiment")

    ids = sorted(selected["id"].unique())

    query_id = st.selectbox(
        "Benchmark query",
        ids,
        key="master_retrieval_query"
    )

    cases = selected[selected["id"] == query_id]

    st.write(cases.iloc[0]["query"])

    for _, row in cases.iterrows():

        with st.expander(row["Algorithm"]):

            st.write({
                "Precision": row["precision"],
                "Recall": row["recall"],
                "F1": row["f1"],
                "Reciprocal rank": row["reciprocal_rank"],
                "Latency (ms)": row["latency_ms"]
            })

            st.write("Ranked document IDs")
            st.json(row["retrieved_document_ids"])

    download_table(
        selected,
        "filtered_retrieval_experiments.csv",
        "master_retrieval_download"
    )

    limitations(data)


# ==================================================
# 5. BENCHMARK EXPLORER
# ==================================================

def render_benchmark():

    st.header("Frozen benchmark explorer")

    data = read_json(EVAL / "independent_results.json")

    if not data:
        st.warning("Final benchmark results unavailable.")
        return

    st.caption(
        "Held-out end-to-end benchmark. Answer labels are "
        "AI-assisted and developer-confirmed, not independently "
        "human-annotated."
    )

    df = pd.DataFrame(data["per_query"])

    cols = st.columns(2)

    categories = cols[0].multiselect(
        "Investigation categories",
        sorted(df["category"].unique()),
        default=sorted(df["category"].unique()),
        key="master_benchmark_categories"
    )

    labels = cols[1].multiselect(
        "Answer quality",
        sorted(df["answer_label"].unique()),
        default=sorted(df["answer_label"].unique()),
        key="master_benchmark_labels"
    )

    filtered = df[
        df["category"].isin(categories)
        & df["answer_label"].isin(labels)
    ].copy()

    if filtered.empty:
        st.warning("No queries match the selected filters.")
        return

    counts = filtered["answer_label"].value_counts()

    correct = int(counts.get("correct", 0))
    partial = int(counts.get("partial", 0))
    total = len(filtered)

    cols = st.columns(4)

    cols[0].metric("Selected queries", total)

    cols[1].metric(
        "Strict accuracy",
        pct(correct / total)
    )

    cols[2].metric(
        "Partial-credit score",
        pct((correct + 0.5 * partial) / total)
    )

    cols[3].metric(
        "Mean latency",
        f"{filtered['latency_ms'].mean():.2f} ms"
    )

    st.caption(
        "Metrics reflect the selected subset. Filtering by "
        "answer label changes the denominator."
    )

    grouped = filtered.groupby(
        ["category", "answer_label"]
    ).size().reset_index(name="Queries")

    show_chart(px.bar(
        grouped,
        x="category",
        y="Queries",
        color="answer_label",
        color_discrete_map=COLORS,
        barmode="stack",
        title="Answer quality by category"
    ))

    show_chart(px.box(
        filtered,
        x="category",
        y="latency_ms",
        color="category",
        title="End-to-end query latency"
    ))

    st.subheader("Routing analysis")

    routing = pd.crosstab(
        filtered["category"],
        filtered["route"]
    )

    show_chart(px.imshow(
        routing,
        text_auto=True,
        color_continuous_scale="Blues",
        labels={
            "x": "Selected route",
            "y": "Query category",
            "color": "Queries"
        }
    ))

    columns = [
        "id", "category", "query", "route",
        "status", "answer_label", "reference_count",
        "returned_count", "true_positives",
        "false_positives", "false_negatives",
        "latency_ms"
    ]

    show_table(filtered[
        [c for c in columns if c in filtered.columns]
    ])

    st.subheader("Inspect individual investigation")

    query_id = st.selectbox(
        "Query ID",
        sorted(filtered["id"].unique()),
        key="master_benchmark_query"
    )

    row = filtered[
        filtered["id"] == query_id
    ].iloc[0].to_dict()

    st.markdown("**" + row["query"] + "**")

    cols = st.columns(4)

    cols[0].metric(
        "Answer quality",
        human(row["answer_label"])
    )

    cols[1].metric(
        "True positives",
        row["true_positives"]
    )

    cols[2].metric(
        "False positives",
        row["false_positives"]
    )

    cols[3].metric(
        "Missing references",
        row["false_negatives"]
    )

    benchmark = read_json(EVAL / "benchmark.json") or {}

    reference = next(
        (
            q for q in benchmark.get("queries", [])
            if q.get("id") == query_id
        ),
        {}
    )

    predictions = read_json(
        EVAL / "benchmark_predictions.json"
    ) or {}

    prediction = next(
        (
            p for p in predictions.get("predictions", [])
            if p.get("id", p.get("query_id")) == query_id
        ),
        {}
    )

    result = prediction.get("result") or {}

    left, right = st.columns(2)

    with left:

        st.markdown("#### Expected answer")
        st.json(reference.get("expected_answer", {}))

    with right:

        st.markdown("#### Recorded answer")

        if result:
            st.text(result.get("answer", "Unavailable"))
        else:
            st.write("Prediction result unavailable.")

    if result:

        with st.expander("Recorded investigation evidence"):
            render_evidence(result)

    with st.expander("Reference evidence IDs"):
        st.json(reference.get("relevant_document_ids", []))

    with st.expander("False positive and missing evidence"):
        st.json({
            "false_positives":
                row.get("false_positive_ids", []),
            "missing_references":
                row.get("missing_reference_ids", [])
        })

    with st.expander("Answer assessment and metrics"):
        st.json(row)

    download_table(
        filtered,
        "filtered_benchmark_results.csv",
        "master_benchmark_download"
    )

    limitations(data)


# ==================================================
# 6. VERIFICATION AND REASONING
# ==================================================

def render_reasoning():

    st.header("Verification and reasoning laboratory")

    st.caption(
        "Development regression and integration tests — "
        "not independent generalization accuracy."
    )

    choice = st.radio(
        "Reasoning component",
        [
            "Claim verification",
            "NLI and scope",
            "Association verification",
            "Conflict analysis"
        ],
        horizontal=True,
        key="master_reasoning_component"
    )

    functions = {
        "Claim verification":
            render_verification_evaluation,
        "NLI and scope":
            render_nli_evaluation,
        "Association verification":
            render_association_evaluation,
        "Conflict analysis":
            render_conflict_evaluation
    }

    functions[choice]()


# ==================================================
# 7. LIVE DEMONSTRATION
# ==================================================

def render_live(load_pipeline):

    st.header("Live software demonstration")
    st.caption("Actual execution of the production pipeline")

    if st.session_state.get("index_update_pending"):

        st.warning(
            "Document indexing is incomplete. "
            "Complete indexing before running investigations."
        )

        return

    examples = [
        "Find recall D-0232-2019",
        "Why was D-0232-2019 issued?",
        "What is a drug shortage?",
        "Find Testosterone recalls between 2018 and 2020",
        "Find other recalls by the company responsible for D-0232-2019",
        "Find recalls and shortages for Bupivacaine Hydrochloride Injection",
        "What is the area of a triangle?",
        "Custom query"
    ]

    example = st.selectbox(
        "Demonstration scenario",
        examples,
        key="master_live_example"
    )

    query = st.text_area(
        "Investigation query",
        value="" if example == "Custom query" else example,
        key=f"master_live_text_{examples.index(example)}"
    )

    cols = st.columns(2)

    k = cols[0].slider(
        "Live retrieval depth",
        1, 20, 5,
        key="master_live_k"
    )

    method = cols[1].selectbox(
        "Execution mode",
        [
            "Adaptive investigation",
            "Compare raw retrieval methods"
        ],
        key="master_live_method"
    )

    if st.button(
        "Execute live demonstration",
        type="primary",
        key="master_live_run"
    ):

        if not query.strip():
            st.warning("Enter an investigation query.")
            return

        st.session_state.pop("master_live_result", None)

        try:

            with st.spinner("Executing production software..."):

                pipeline = load_pipeline()

                if method == "Adaptive investigation":

                    start = time.perf_counter()

                    result = pipeline.run(query, top_k=k)

                    elapsed = (
                        time.perf_counter() - start
                    ) * 1000

                    output = {
                        "mode": method,
                        "query": query,
                        "k": k,
                        "result": result,
                        "wall_latency_ms": elapsed
                    }

                else:

                    hybrid = pipeline.search.hybrid

                    rows = []
                    rankings = {}

                    for name in [
                        "BM25",
                        "Semantic",
                        "Hybrid RRF"
                    ]:

                        start = time.perf_counter()

                        if name == "BM25":

                            records = hybrid.bm25.search(
                                query, top_k=k
                            )

                        elif name == "Semantic":

                            records, _ = hybrid.semantic.search(
                                query,
                                top_k=k,
                                level="document"
                            )

                        else:

                            records = hybrid.search(
                                query,
                                top_k=k,
                                depth=20
                            )

                        elapsed = (
                            time.perf_counter() - start
                        ) * 1000

                        rankings[name] = records

                        rows.append({
                            "Algorithm": name,
                            "Returned documents": len(records),
                            "Latency (ms)": elapsed
                        })

                    output = {
                        "mode": method,
                        "query": query,
                        "k": k,
                        "rows": rows,
                        "rankings": rankings
                    }

                st.session_state["master_live_result"] = output

        except Exception as exc:

            st.error(f"Live execution failed: {exc}")

    output = st.session_state.get("master_live_result")

    if not output:
        return

    st.divider()

    st.caption(
        f"Last executed query: {output['query']} | "
        f"K={output['k']} | {output['mode']}"
    )

    if output["mode"] == "Adaptive investigation":

        result = output["result"]

        cols = st.columns(4)

        cols[0].metric(
            "Route",
            human(result["route"])
        )

        cols[1].metric(
            "Sources",
            len(result["sources"])
        )

        cols[2].metric(
            "Supported facts",
            len(result["supported_facts"])
        )

        cols[3].metric(
            "Wall latency",
            f"{output['wall_latency_ms']:.2f} ms"
        )

        st.write("Status:", human(result["status"]))

        st.subheader("Investigation answer")
        st.text(result["answer"])

        if result["route"] == "multi_step":

            st.caption(
                "Structured multi-step retrieval is not "
                "globally limited by K."
            )

        if result.get("missing_information"):

            with st.expander("Missing information", expanded=True):

                st.json(result["missing_information"])

        render_evidence(result)

        with st.expander("Full execution output"):
            st.json(result)

    else:

        df = pd.DataFrame(output["rows"])

        show_table(df.round(3))

        show_chart(px.bar(
            df,
            x="Algorithm",
            y="Latency (ms)",
            color="Algorithm",
            color_discrete_map=COLORS,
            title="Live retrieval latency"
        ))

        for name, records in output["rankings"].items():

            with st.expander(name):
                st.json(records)

        st.info(
            "Custom queries have no independently established "
            "ground truth. Precision and recall cannot be "
            "calculated automatically from these results."
        )


# ==================================================
# 8. RESOURCE OPTIMIZATION
# ==================================================

def render_resources():

    st.header("Resource optimization laboratory")

    st.subheader("Measured retrieval depth trade-offs")

    data = read_json(
        EVAL / "retrieval_ablation_results.json"
    )

    if data:

        rows = []

        for method, depths in data["depth_results"].items():

            for k, metrics in depths.items():

                rows.append({
                    "Algorithm": METHOD_NAMES.get(method, method),
                    "K": int(k),
                    "Recall (%)": metrics["recall"] * 100,
                    "Precision (%)": metrics["precision"] * 100,
                    "Latency (ms)": metrics["mean_latency_ms"]
                })

        df = pd.DataFrame(rows).sort_values("K")

        show_chart(px.scatter(
            df,
            x="Latency (ms)",
            y="Recall (%)",
            color="Algorithm",
            color_discrete_map=COLORS,
            text="K",
            hover_data=["Precision (%)"],
            title="Measured latency versus evidence recall"
        ))

    st.subheader("Theoretical embedding memory calculator")

    st.warning(
        "The following calculations are analytical estimates, "
        "not measured performance for alternative models."
    )

    profile = get_profile()

    default_chunks = (
        profile["chunks"] if profile else 37456
    )

    cols = st.columns(3)

    chunks = cols[0].number_input(
        "Indexed chunks",
        min_value=1,
        max_value=100000000,
        value=int(default_chunks),
        step=1000,
        key="master_resource_chunks"
    )

    dimensions = cols[1].selectbox(
        "Embedding dimensions",
        [128, 256, 384, 512, 768, 1024, 1536],
        index=2,
        key="master_resource_dimensions"
    )

    precision = cols[2].selectbox(
        "Storage precision",
        ["FP32", "FP16", "INT8"],
        key="master_resource_precision"
    )

    bytes_per_value = {
        "FP32": 4,
        "FP16": 2,
        "INT8": 1
    }[precision]

    memory = chunks * dimensions * bytes_per_value

    cols = st.columns(3)

    cols[0].metric(
        "Vector storage",
        f"{memory / 1024**2:,.2f} MiB"
    )

    cols[1].metric(
        "Vector components scanned",
        f"{chunks * dimensions:,}"
    )

    cols[2].metric(
        "Storage per vector",
        f"{dimensions * bytes_per_value:,} bytes"
    )

    st.latex(r"M = N \times d \times b")

    st.latex(r"T_{\mathrm{exact}} = O(Nd)")

    st.caption(
        "Excludes model weights, metadata, temporary tensors "
        "and approximate-index overhead. INT8 storage does "
        "not imply unchanged retrieval accuracy."
    )

    st.subheader("Theoretical chunk and context calculator")

    cols = st.columns(3)

    document_tokens = cols[0].number_input(
        "Document tokens",
        min_value=1,
        value=2000,
        key="master_document_tokens"
    )

    chunk_size = cols[1].slider(
        "Chunk size",
        32, 512, 220,
        key="master_chunk_size"
    )

    overlap = cols[2].slider(
        "Chunk overlap",
        0,
        chunk_size - 1,
        min(40, chunk_size - 1),
        key="master_chunk_overlap"
    )

    import math

    estimated_chunks = 1 + math.ceil(
        max(0, document_tokens - chunk_size)
        / (chunk_size - overlap)
    )

    k = st.slider(
        "Retrieved chunks",
        1, 20, 5,
        key="master_context_k"
    )

    context_limit = st.select_slider(
        "Hypothetical context budget",
        options=[64, 128, 256, 512, 1024, 2048, 4096],
        value=256,
        key="master_context_limit"
    )

    context_tokens = k * chunk_size

    cols = st.columns(3)

    cols[0].metric(
        "Estimated chunks",
        estimated_chunks
    )

    cols[1].metric(
        "Maximum retrieved tokens",
        context_tokens
    )

    cols[2].metric(
        "Tokens exceeding budget",
        max(0, context_tokens - context_limit)
    )

    st.caption(
        "Illustrative fixed-window calculation. Production "
        "retrieval returns documents, and the extractive "
        "answer system scores passages separately rather than "
        "concatenating all retrieved chunks into an LLM prompt."
    )

    st.subheader("Section G — Experimental coverage")

    coverage = [
        ["Model size", "Partial",
         "Classifier storage, accuracy and latency comparisons"],
        ["Chunk size", "Future experiment",
         "Controlled 64/128/220-token comparison"],
        ["Retrieval depth", "Measured",
         "600 retrieval executions across five depths"],
        ["Embedding model", "Partial",
         "MiniLM similarity and encoding tests"],
        ["Exact vs approximate index", "Future experiment",
         "Compare exact dense search with HNSW"],
        ["Context length", "Future experiment",
         "Controlled token-budget evaluation"],
        ["Generation latency", "Partial",
         "End-to-end latency; isolated synthesis profiling pending"]
    ]

    show_table(pd.DataFrame(
        coverage,
        columns=["Factor", "Coverage", "Evidence or future work"]
    ))

    st.info(
        "Additional controlled experiments were deferred "
        "because of the five-day project development constraint. "
        "Theoretical calculators do not replace experimental "
        "validation."
    )


# ==================================================
# 9. EXPERIMENT ARCHIVE
# ==================================================

def render_archive():

    st.header("Experiment archive")

    paths = sorted(
        list(EVAL.glob("*.json"))
        + list(INTENT.glob("*.json"))
        + list(EVAL.glob("*.md"))
    )

    if not paths:
        st.warning("No saved experiment files found.")
        return

    rows = []

    for path in paths:

        rows.append({
            "File": str(path.relative_to(ROOT)),
            "Size (KiB)": round(
                path.stat().st_size / 1024, 2
            )
        })

    show_table(pd.DataFrame(rows))

    names = {
        str(path.relative_to(ROOT)): path
        for path in paths
    }

    selected = st.selectbox(
        "Inspect experiment artifact",
        list(names),
        key="master_archive_file"
    )

    path = names[selected]

    st.download_button(
        "Download original artifact",
        path.read_bytes(),
        file_name=path.name,
        mime=(
            "application/json"
            if path.suffix == ".json"
            else "text/markdown"
        ),
        key="master_archive_download"
    )

    if st.checkbox(
        "Display complete artifact",
        key="master_archive_preview"
    ):

        if path.suffix == ".json":
            st.json(read_json(path))
        else:
            st.text(path.read_text(encoding="utf-8"))


# ==================================================
# MASTER DASHBOARD ENTRY POINT
# ==================================================

def render_master_dashboard(load_pipeline):

    st.header("SupplyTrace | Research & Performance")

    st.caption(
        "Interactive NLP engineering, evaluation and "
        "investigation demonstration"
    )

    st.toggle(
        "Presentation mode — enlarged charts",
        key="master_presentation"
    )

    sections = {
        "01 · Research overview": render_overview,
        "02 · Data intelligence": render_data_intelligence,
        "03 · Classification": render_classification,
        "04 · Retrieval performance": render_retrieval_performance,
        "05 · Benchmark explorer": render_benchmark,
        "06 · Verification & reasoning": render_reasoning,
        "07 · Live demonstration": lambda: render_live(load_pipeline),
        "08 · Resource optimization": render_resources,
        "09 · Experiment archive": render_archive
    }

    selected = st.selectbox(
        "Research workspace",
        list(sections),
        key="master_workspace"
    )

    st.divider()

    sections[selected]()
