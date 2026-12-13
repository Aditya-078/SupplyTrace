import streamlit as st

from src.reasoning.answer_generator import (
    load_document,
    original_record
)


TASK_LABELS = {
    "retrieve_recall_relationships": "Identify recall details",
    "retrieve_drug_recalls": "Find drug recall records",
    "retrieve_drug_shortages": "Find drug shortage records",
    "retrieve_other_company_recalls": "Find other company recalls"
}


def render_document(document_id):

    document = load_document(document_id)

    if not document:
        st.warning("Original document unavailable.")
        return

    st.write("**Title:**", document.get("title"))

    st.write("**Source type:**", document.get("source_type"))

    st.write(
        "**Publication date:**",
        document.get("published_at") or "Not available"
    )

    st.caption(f"Document ID: {document_id}")

    if document.get("source_url"):
        st.markdown(
            f"[Open source website]({document['source_url']})"
        )

    st.markdown("**Document text**")

    st.text(document.get("text") or "")

    record = original_record(document)

    if record:

        st.markdown("**Original structured record**")

        st.json(record, expanded=False)


def render_claims(claims):

    if not claims:
        st.info("No claims in this category.")
        return

    for index, claim in enumerate(claims, 1):

        with st.expander(
            f"{index}. {claim.get('claim', 'Evidence record')}"
        ):

            st.write(
                "**Status:**",
                claim.get("status", "Unknown")
            )

            st.write(
                "**Method:**",
                claim.get("method") or "Not specified"
            )

            if claim.get("field"):
                st.write(
                    "**Verified field:**",
                    claim["field"]
                )

            if claim.get("semantic_similarity") is not None:

                st.write(
                    "**Semantic similarity:**",
                    round(claim["semantic_similarity"], 4)
                )

            if claim.get("document_id"):

                render_document(claim["document_id"])


def render_evidence(result):

    tabs = st.tabs([
        "Verified facts",
        "Evidence",
        "Investigation steps",
        "Conflicts",
        "Sources",
        "Unverified claims"
    ])

    with tabs[0]:

        facts = result.get("supported_facts", [])

        st.subheader(f"Supported facts ({len(facts)})")

        render_claims(facts)

    with tabs[1]:

        passages = result.get("extracted_passages", [])

        if passages:

            st.subheader("Relevant source passages")

            st.caption(
                "Semantic relevance does not establish "
                "factual entailment."
            )

            render_claims(passages)

        records = result.get("evidence_records", [])

        st.subheader(f"Source evidence ({len(records)})")

        render_claims(records)

    with tabs[2]:

        investigation = result.get("investigation")

        if not investigation:

            st.info(
                "This query does not require "
                "a multi-step investigation."
            )

        else:

            for index, step in enumerate(
                investigation.get("steps", []), 1
            ):

                label = TASK_LABELS.get(
                    step["task"],
                    step["task"]
                )

                evidence = step.get("evidence", [])

                ids = {
                    item["document_id"]
                    for item in evidence
                    if item.get("document_id")
                }

                with st.expander(
                    f"Step {index}: {label}",
                    expanded=True
                ):

                    st.write("**Input:**", step["input"])

                    st.metric(
                        "Distinct retrieved records",
                        len(ids)
                    )

                    if step.get("depends_on"):

                        st.caption(
                            f"Depends on: "
                            f"{step['depends_on']}"
                        )

                    if not evidence:

                        st.warning(
                            "No matching evidence retrieved."
                        )

                    else:

                        st.json(evidence, expanded=False)

    with tabs[3]:

        conflicts = result.get("conflicts", [])

        st.subheader(
            f"Conflicts and discrepancies ({len(conflicts)})"
        )

        if not conflicts:

            st.info(
                "No conflicts detected in the "
                "analyzed evidence."
            )

        for index, conflict in enumerate(conflicts, 1):

            with st.expander(
                f"Discrepancy {index}",
                expanded=True
            ):

                st.warning(
                    "This evidence requires interpretation "
                    "or further review."
                )

                st.json(conflict, expanded=True)

    with tabs[4]:

        sources = result.get("sources", [])

        st.subheader(f"Source documents ({len(sources)})")

        st.caption(
            "Source URLs may point to the FDA dataset "
            "rather than individual record pages."
        )

        if sources:

            selected = st.selectbox(
                "Select a document to inspect",
                options=range(len(sources)),
                format_func=lambda i: (
                    f"{i + 1}. "
                    f"{sources[i].get('title', 'Document')[:100]}"
                )
            )

            render_document(
                sources[selected]["document_id"]
            )

    with tabs[5]:

        claims = result.get("unverified_claims", [])

        st.subheader(
            f"Unverified claims ({len(claims)})"
        )

        render_claims(claims)
