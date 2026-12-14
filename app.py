from src.ui.master_dashboard import render_master_dashboard
from src.ui.evaluation import render_evaluation_dashboard
import sqlite3
import streamlit as st
from src.ui.retrieval_lab import render_retrieval_lab
from src.ui.evidence import render_evidence
from src.ui.documents import render_document_management

from src.reasoning.pipeline import InvestigationPipeline
from src.reasoning.answer_generator import DB_PATH


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="SupplyTrace",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# Backend initialization
# --------------------------------------------------

@st.cache_resource
def load_pipeline():
    return InvestigationPipeline()


@st.cache_data
def database_statistics():

    with sqlite3.connect(DB_PATH) as conn:

        documents = conn.execute(
            """
            SELECT COUNT(*)
            FROM documents
            WHERE duplicate_of IS NULL
            """
        ).fetchone()[0]

        entities = conn.execute(
            "SELECT COUNT(*) FROM entities"
        ).fetchone()[0]

        relationships = conn.execute(
            "SELECT COUNT(*) FROM relationships"
        ).fetchone()[0]

    return documents, entities, relationships


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:

    st.title("SupplyTrace")

    st.caption(
        "Pharmaceutical Intelligence & Investigation"
    )

    st.divider()

    page = st.radio(
        "WORKSPACE",
        [
            "Master Research Dashboard",
            "Investigation",
            "Document Management",
            "Retrieval Laboratory",
            "Evaluation Dashboard"
        ]
    )

    st.divider()

    st.subheader("Investigation settings")

    top_k = st.slider(
        "Retrieval depth",
        min_value=3,
        max_value=20,
        value=5
    )

    st.caption("Retrieval mode: Adaptive")

    st.divider()

    st.caption("SupplyTrace v1.0")
    st.caption("MSc Applied Data Science & AI")
    st.caption("NLP Examination Project")


# --------------------------------------------------
# Main dashboard
# --------------------------------------------------

st.title("SupplyTrace")

st.caption(
    "Evidence-grounded pharmaceutical supply chain intelligence"
)

documents, entities, relationships = database_statistics()

col1, col2, col3 = st.columns(3)

col1.metric("Indexed documents", f"{documents:,}")
col2.metric("Extracted entities", f"{entities:,}")
col3.metric("Relationships", f"{relationships:,}")

st.divider()


# --------------------------------------------------
# Investigation workspace
# --------------------------------------------------

if page == "Master Research Dashboard":

    render_master_dashboard(load_pipeline)

elif page == "Investigation":

    if st.session_state.get("index_update_pending"):

        st.warning(
            "Document indexing is incomplete. "
            "Return to Document Management and retry."
        )

        st.stop()

    st.header("Investigation workspace")

    st.caption(
        "Investigate pharmaceutical recalls, shortages, "
        "regulatory records and cross-document relationships."
    )

    examples = [
        "Custom investigation",
        "Why was D-0232-2019 issued?",
        "Find recall D-0232-2019",
        "What is a drug shortage?",
        "Find Testosterone recalls between 2018 and 2020",
        "Find recalls and shortages for Glycopyrrolate Injection",
        "Find shortages for the drug recalled in D-0250-2021",
        "Find other recalls by the company responsible for D-0232-2019",
        "Find recalls and shortages for Bupivacaine Hydrochloride Injection"
    ]

    example = st.selectbox(
        "Example investigations",
        examples
    )

    query = st.text_area(
        "Investigation query",
        value="" if example == examples[0] else example,
        height=100,
        placeholder="Enter your investigation question...",
        key=f"query_{examples.index(example)}"
    )

    if st.button(
        "Run investigation",
        type="primary",
        use_container_width=True
    ):

        if not query.strip():

            st.warning("Please enter an investigation query.")

        else:

            st.session_state.pop("investigation_result", None)

            try:

                with st.spinner("Investigating source records..."):

                    pipeline = load_pipeline()

                    result = pipeline.run(
                        query,
                        top_k=top_k
                    )

                    st.session_state[
                        "investigation_result"
                    ] = result

            except Exception as error:

                st.error(f"Investigation failed: {error}")


    # --------------------------------------------------
    # Investigation results
    # --------------------------------------------------

    result = st.session_state.get(
        "investigation_result"
    )

    if result:

        st.divider()

        st.subheader("Investigation result")

        st.caption(
            f"Query: {result['query']}"
        )

        status = result["status"]

        if status in (
            "supported",
            "completed",
            "records_found"
        ):

            st.success(
                status.replace("_", " ").title()
            )

        elif status == "evidence_found":

            st.info("Relevant source evidence found")

        elif status == "partial":

            st.warning("Partial investigation")

        else:

            st.warning(
                status.replace("_", " ").title()
            )

        c1, c2, c3, c4 = st.columns(4)

        c1.caption("Retrieval route")
        c1.markdown(
            "**" + result["route"].replace("_", " ").title() + "**"
        )

        c2.metric(
            "Sources",
            len(result["sources"])
        )

        c3.metric(
            "Supported facts",
            len(result["supported_facts"])
        )

        c4.metric(
            "Latency (ms)",
            f"{result['latency_ms']:.1f}"
        )

        st.subheader("Answer")

        display_answer = result["answer"]

        labels = {
            "retrieve_recall_relationships": "Identify recall details",
            "retrieve_drug_recalls": "Find drug recalls",
            "retrieve_drug_shortages": "Find drug shortages",
            "retrieve_other_company_recalls": "Find other company recalls"
        }

        for task, label in labels.items():
            display_answer = display_answer.replace(task, label)

        st.text(display_answer)

        if result["route"] == "multi_step":

            st.caption(
                "Multi-step investigations use structured retrieval. "
                "The retrieval depth setting does not limit "
                "the total matching records."
            )

        verification = result.get(
            "association_verification"
        )

        if verification and verification["checked"]:

            st.subheader("Association verification")

            supported = verification["supported"]
            checked = verification["checked"]

            st.write(
                f"{supported} of {checked} checks supported"
            )

            st.progress(supported / checked)

        if result["missing_information"]:

            with st.expander(
                "Missing information and uncertainty",
                expanded=True
            ):

                for item in result["missing_information"]:
                    st.write("-", item)

        if result["inferences"]:

            with st.expander("Investigation inferences"):

                for item in result["inferences"]:
                    st.write("-", item)

        with st.expander("Retrieval attempts"):

            st.dataframe(
                result["retrieval_attempts"],
                use_container_width=True,
                hide_index=True
            )

        st.divider()

        st.subheader("Evidence and source inspection")

        render_evidence(result)

        with st.expander("Raw investigation output"):

            st.json(result)


# --------------------------------------------------
# Remaining workspaces
# --------------------------------------------------

elif page == "Document Management":

    render_document_management()


elif page == "Retrieval Laboratory":

    if st.session_state.get("index_update_pending"):

        st.warning(
            "Document indexing is incomplete."
        )

        st.stop()

    render_retrieval_lab(load_pipeline)


elif page == "Evaluation Dashboard":

    render_evaluation_dashboard()
