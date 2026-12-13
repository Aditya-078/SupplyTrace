import time
from itertools import combinations

import pandas as pd
import streamlit as st

from src.reasoning.answer_generator import load_document
from src.ui.evidence import render_document


def prepare_results(results, score_field):

    rows = []

    for rank, item in enumerate(results, 1):

        document_id = item["document_id"]

        document = load_document(document_id) or {}

        rows.append({
            "rank": rank,
            "document_id": document_id,
            "title": document.get("title", "Unknown"),
            "source_type": document.get("source_type"),
            "published_at": document.get("published_at"),
            "score": item.get(score_field)
        })

    return rows


def compare_retrieval(pipeline, query, top_k):

    hybrid = pipeline.search.hybrid

    # BM25 retrieval

    start = time.perf_counter()

    bm25_results = hybrid.bm25.search(
        query,
        top_k=top_k
    )

    bm25_time = (
        time.perf_counter() - start
    ) * 1000

    # Semantic retrieval at document level

    start = time.perf_counter()

    semantic_results, semantic_timings = hybrid.semantic.search(
        query,
        top_k=top_k,
        level="document"
    )

    semantic_time = (
        time.perf_counter() - start
    ) * 1000

    # Hybrid retrieval

    start = time.perf_counter()

    hybrid_results = hybrid.search(
        query,
        top_k=top_k,
        depth=20
    )

    hybrid_time = (
        time.perf_counter() - start
    ) * 1000

    return {
        "query": query,
        "top_k": top_k,
        "methods": {
            "BM25": {
                "latency_ms": bm25_time,
                "score_name": "BM25 relevance",
                "results": prepare_results(
                    bm25_results, "score"
                )
            },
            "Semantic": {
                "latency_ms": semantic_time,
                "score_name": "Cosine similarity",
                "results": prepare_results(
                    semantic_results, "score"
                )
            },
            "Hybrid": {
                "latency_ms": hybrid_time,
                "score_name": "RRF score",
                "results": prepare_results(
                    hybrid_results, "rrf_score"
                )
            }
        }
    }


def render_overlap(methods):

    st.subheader("Retrieval overlap")

    sets = {
        name: {
            row["document_id"]
            for row in method["results"]
        }
        for name, method in methods.items()
    }

    rows = []

    for first, second in combinations(sets, 2):

        intersection = sets[first] & sets[second]
        union = sets[first] | sets[second]

        similarity = (
            len(intersection) / len(union)
            if union else 0
        )

        rows.append({
            "Comparison": f"{first} vs {second}",
            "Common documents": len(intersection),
            "Combined unique documents": len(union),
            "Jaccard similarity": round(similarity, 4)
        })

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True
    )

    common = set.intersection(*sets.values())

    columns = st.columns(4)

    columns[0].metric(
        "Common to all methods",
        len(common)
    )

    for column, name in zip(columns[1:], sets):

        others = set.union(*[
            values
            for other, values in sets.items()
            if other != name
        ])

        unique = sets[name] - others

        column.metric(
            f"{name} only",
            len(unique)
        )

    st.caption(
        "Overlap measures agreement between retrieval methods, "
        "not retrieval accuracy."
    )


def render_retrieval_lab(load_pipeline):

    st.header("Retrieval Laboratory")

    st.caption(
        "Compare lexical, semantic and hybrid retrieval "
        "using the same query."
    )

    examples = [
        "D-0232-2019",
        "Medicine supply disruptions",
        "Testosterone contamination",
        "Glycopyrrolate Injection",
        "Paracetamol"
    ]

    example = st.selectbox(
        "Example search",
        examples
    )

    query = st.text_input(
        "Search query",
        value=example,
        key=f"lab_query_{examples.index(example)}"
    )

    top_k = st.slider(
        "Number of retrieved documents",
        min_value=1,
        max_value=20,
        value=5,
        key="lab_top_k"
    )

    if st.button(
        "Compare retrieval methods",
        type="primary",
        use_container_width=True
    ):

        if not query.strip():

            st.warning("Enter a search query.")

        else:

            st.session_state.pop(
                "retrieval_comparison", None
            )

            try:

                with st.spinner(
                    "Running retrieval comparison..."
                ):

                    pipeline = load_pipeline()

                    result = compare_retrieval(
                        pipeline,
                        query,
                        top_k
                    )

                    st.session_state[
                        "retrieval_comparison"
                    ] = result

            except Exception as error:

                st.error(f"Comparison failed: {error}")

    comparison = st.session_state.get(
        "retrieval_comparison"
    )

    if not comparison:
        return

    methods = comparison["methods"]

    st.divider()

    st.subheader("Comparison results")

    st.caption(
        f"Query: {comparison['query']} | "
        f"Top-k: {comparison['top_k']}"
    )

    columns = st.columns(3)

    for column, (name, method) in zip(
        columns,
        methods.items()
    ):

        with column:

            st.subheader(name)

            st.metric(
                "Latency (ms)",
                f"{method['latency_ms']:.2f}"
            )

            st.caption(method["score_name"])

            st.write(
                f"Retrieved: {len(method['results'])}"
            )

            for row in method["results"]:

                with st.container(border=True):

                    st.markdown(
                        f"**Rank {row['rank']}**"
                    )

                    st.write(row["title"][:180])

                    score = row["score"]

                    if score is not None:

                        st.caption(
                            f"Score: {score:.6f}"
                        )

                    st.caption(
                        row["source_type"] or "Unknown"
                    )

    st.info(
        "BM25, cosine similarity and RRF scores "
        "use different mathematical scales. "
        "Their numerical values are not directly comparable."
    )

    st.subheader("Retrieval latency comparison")

    latency = pd.DataFrame([
        {
            "Method": name,
            "Latency (ms)": method["latency_ms"]
        }
        for name, method in methods.items()
    ])

    st.bar_chart(
        latency.set_index("Method")
    )

    st.caption(
        "Wall-clock retrieval time excludes model initialization "
        "and UI rendering. Single-run measurements may vary."
    )

    render_overlap(methods)

    st.divider()

    st.subheader("Inspect retrieved evidence")

    selected_method = st.selectbox(
        "Retrieval method",
        list(methods)
    )

    records = methods[selected_method]["results"]

    if records:

        selected = st.selectbox(
            "Select retrieved document",
            options=range(len(records)),
            format_func=lambda i: (
                f"Rank {records[i]['rank']}: "
                f"{records[i]['title'][:100]}"
            )
        )

        render_document(
            records[selected]["document_id"]
        )

    else:

        st.info("No documents retrieved.")
