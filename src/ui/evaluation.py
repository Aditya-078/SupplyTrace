import json
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px


EVALUATION_DIR = Path("data/evaluation")
INTENT_FILE = Path("data/intent/test_comparison.json")


def load_json(path):
    if not path.exists():
        return None

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        st.warning(f"Could not load {path.name}: {error}")
        return None


def render_intent_evaluation():
    st.subheader("Intent Classification")

    data = load_json(INTENT_FILE)

    if data is None:
        st.warning("Intent evaluation results unavailable.")
        return

    models = data["models"]

    st.caption(
        f"Held-out synthetic test set: "
        f"{data['test_samples']} queries. "
        "These results measure intent classification, "
        "not end-to-end investigation accuracy."
    )

    best = max(models, key=lambda x: x["accuracy"])

    c1, c2, c3 = st.columns(3)

    c1.metric("Best Accuracy", f"{best['accuracy']:.2%}")
    c2.metric("Macro F1", f"{best['macro_f1']:.2%}")
    c3.metric(
        "Mean Inference Latency",
        f"{best['mean_latency_ms']:.2f} ms"
    )

    rows = []

    for model in models:
        rows.append({
            "Model": model["model"],
            "Accuracy (%)": model["accuracy"] * 100,
            "Precision (%)": model["macro_precision"] * 100,
            "Recall (%)": model["macro_recall"] * 100,
            "Macro F1 (%)": model["macro_f1"] * 100,
            "Latency (ms)": model["mean_latency_ms"]
        })

    df = pd.DataFrame(rows)

    st.dataframe(
        df.round(4),
        use_container_width=True,
        hide_index=True
    )

    chart = px.bar(
        df,
        x="Model",
        y=["Accuracy (%)", "Macro F1 (%)"],
        barmode="group",
        title="Classification Performance"
    )

    chart.update_yaxes(range=[0, 105])

    st.plotly_chart(chart, use_container_width=True)

    latency_chart = px.bar(
        df,
        x="Model",
        y="Latency (ms)",
        log_y=True,
        title="Inference Latency — Logarithmic Scale"
    )

    st.plotly_chart(
        latency_chart,
        use_container_width=True
    )

    selected = st.selectbox(
        "Inspect classifier",
        options=[model["model"] for model in models]
    )

    model = next(
        item for item in models
        if item["model"] == selected
    )

    matrix = px.imshow(
        model["confusion_matrix"],
        x=model["labels"],
        y=model["labels"],
        text_auto=True,
        color_continuous_scale="Blues",
        labels={
            "x": "Predicted intent",
            "y": "Actual intent",
            "color": "Count"
        },
        title=f"Confusion Matrix — {selected}"
    )

    st.plotly_chart(matrix, use_container_width=True)

    with st.expander("Per-class classification report"):
        st.json(model["classification_report"])

    st.info(
        "Limitation: template-based synthetic queries "
        "may not represent the full diversity of "
        "real-world user requests."
    )


def render_verification_evaluation():
    st.subheader("Claim Verification")

    data = load_json(
        EVALUATION_DIR / "verification_results.json"
    )

    if data is None:
        st.warning("Verification results unavailable.")
        return

    st.caption("Development regression tests")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Baseline Accuracy",
        f"{data['baseline_accuracy']:.0%}"
    )

    c2.metric(
        "Improved Accuracy",
        f"{data['improved_accuracy']:.0%}",
        delta=(
            f"{(data['improved_accuracy'] - data['baseline_accuracy']) * 100:.0f}"
            " percentage points"
        )
    )

    c3.metric(
        "Tests Passed",
        f"{data['passed']}/{data['total']}"
    )

    df = pd.DataFrame([
        {
            "Configuration": "NLI-only baseline",
            "Accuracy (%)": data["baseline_accuracy"] * 100
        },
        {
            "Configuration": "Improved verification",
            "Accuracy (%)": data["improved_accuracy"] * 100
        }
    ])

    chart = px.bar(
        df,
        x="Configuration",
        y="Accuracy (%)",
        title="Verification Improvement",
        text_auto=True
    )

    chart.update_yaxes(range=[0, 110])

    st.plotly_chart(chart, use_container_width=True)

    rows = []

    for result in data["results"]:
        rows.append({
            "Test": result["test"],
            "Expected": result["expected"],
            "Predicted": result["predicted"],
            "Passed": result["passed"],
            "Latency (ms)": round(result["latency_ms"], 2)
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True
    )

    st.warning(
        "These five development tests demonstrate "
        "regression behaviour, not general verification accuracy."
    )

    with st.expander("Detailed verification evidence"):
        st.json(data["results"])


def render_nli_evaluation():
    st.subheader("Natural Language Inference")

    data = load_json(
        EVALUATION_DIR / "nli_results.json"
    )

    if data is None:
        st.warning("NLI results unavailable.")
        return

    st.caption(f"Model: {data['model']}")

    smoke = data["smoke_test"]
    scope = data["scope_validation"]
    cases = data["real_document_cases"]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "NLI Smoke Tests",
        f"{smoke['passed']}/{smoke['total']}"
    )

    c2.metric(
        "Scope Validation",
        f"{scope['passed']}/{scope['total']}"
    )

    c3.metric(
        "NLI Calls Avoided",
        scope["nli_calls_avoided"]
    )

    st.markdown("#### Computational characteristics")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Parameters",
        f"{data['parameters'] / 1e6:.2f}M"
    )

    c2.metric(
        "Model Size",
        f"{data['model_size_mib']:.2f} MiB"
    )

    c3.metric(
        "Confidence Threshold",
        f"{data['confidence_threshold']:.0%}"
    )

    st.markdown("#### Real-document discrepancy cases")

    rows = []

    for case in cases:
        rows.append({
            "Drug": case["drug"],
            "NDC": case["ndc"],
            "Raw NLI": case["raw_nli"],
            "Confidence": f"{case['confidence']:.2%}",
            "Final Status": case["final_status"],
            "Latency (ms)": case["latency_ms"]
        })

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True
    )

    st.info(
        "Scope-aware reasoning distinguishes potential "
        "contradictions from temporal or regulatory ambiguity."
    )

    if not data.get("threshold_calibrated", False):
        st.warning(
            "NLI confidence is not calibrated as a "
            "probability of factual correctness."
        )

    with st.expander("Recorded limitations"):
        for limitation in data.get("limitations", []):
            st.write(f"- {limitation}")


def render_association_evaluation():
    st.subheader("Multi-step Association Verification")

    data = load_json(
        EVALUATION_DIR / "association_results.json"
    )

    if data is None:
        st.warning("Association results unavailable.")
        return

    investigations = data["investigations"]

    checked = sum(
        item["verification"]["checked"]
        for item in investigations
    )

    supported = sum(
        item["verification"]["supported"]
        for item in investigations
    )

    unverified = sum(
        item["verification"]["unverified"]
        for item in investigations
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Associations Checked", checked)
    c2.metric("Supported Associations", supported)
    c3.metric("Unverified Associations", unverified)

    if checked:
        st.progress(supported / checked)

    rows = []

    for item in investigations:
        verification = item["verification"]

        rows.append({
            "Investigation": item["query"],
            "Checked": verification["checked"],
            "Supported": verification["supported"],
            "Unverified": verification["unverified"]
        })

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True
    )

    st.markdown("#### Negative control")

    if data.get("negative_control_passed"):
        st.success(
            "Negative control passed: a deliberately "
            "incorrect association was rejected."
        )
    else:
        st.warning("Negative control not passed or unavailable.")

    control = data.get("negative_control", {})

    c1, c2, c3 = st.columns(3)

    c1.metric("Checked", control.get("checked", 0))
    c2.metric("Supported", control.get("supported", 0))
    c3.metric("Unverified", control.get("unverified", 0))

    with st.expander("Inspect association evidence"):
        st.json(investigations)

    with st.expander("Inspect negative control evidence"):
        st.json(control)

    st.warning(
        "Verified associations do not establish causal "
        "relationships, identical products or retrieval completeness."
    )


def render_conflict_evaluation():
    st.subheader("Integrated Conflict Analysis")

    data = load_json(
        EVALUATION_DIR / "pipeline_conflict_results.json"
    )

    if data is None:
        st.warning("Conflict evaluation unavailable.")
        return

    passed = sum(
        bool(item.get("passed")) for item in data
    )

    conflicts = sum(
        len(item["result"].get("conflicts", []))
        for item in data
    )

    c1, c2 = st.columns(2)

    c1.metric("Integration Tests", f"{passed}/{len(data)}")
    c2.metric("Discrepancies Detected", conflicts)

    rows = []

    for item in data:
        result = item["result"]

        rows.append({
            "Query": item["query"],
            "Passed": item["passed"],
            "Status": result.get("status", "Unknown"),
            "Discrepancies": len(result.get("conflicts", [])),
            "Latency (ms)": result.get("latency_ms")
        })

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True
    )

    for item in data:
        with st.expander(item["query"]):
            st.json(item["result"].get("conflicts", []))

    st.caption(
        "Development integration tests. Regulatory status "
        "discrepancies are not necessarily genuine contradictions."
    )


def render_independent_evaluation():
    st.subheader("Independent End-to-End Evaluation")

    data = load_json(
        EVALUATION_DIR / "independent_results.json"
    )

    if data is None:
        st.info(
            "Independent benchmark pending. "
            "This section will display the final evaluation "
            "once its results are available."
        )

        st.markdown(
            """
            **Planned evaluation criteria**

            - At least 50 distinct investigation queries
            - Independently checked ground truth
            - Answer correctness
            - Evidence retrieval performance
            - Verification and abstention behaviour
            - Latency and failure analysis
            """
        )
        return

    st.json(data)


def render_evaluation_dashboard():
    st.header("Evaluation Dashboard")

    st.caption(
        "Recorded experimental results, comparative "
        "performance and system reliability."
    )

    st.info(
        "Held-out intent classification, development tests "
        "and independent end-to-end evaluation are reported "
        "separately. They must not be interpreted as a "
        "single overall system accuracy."
    )

    tabs = st.tabs([
        "Intent Classification",
        "Claim Verification",
        "NLI & Scope",
        "Associations",
        "Conflicts",
        "Independent Benchmark"
    ])

    with tabs[0]:
        render_intent_evaluation()

    with tabs[1]:
        render_verification_evaluation()

    with tabs[2]:
        render_nli_evaluation()

    with tabs[3]:
        render_association_evaluation()

    with tabs[4]:
        render_conflict_evaluation()

    with tabs[5]:
        render_independent_evaluation()
