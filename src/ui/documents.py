import os
import sys
import hashlib
import sqlite3
import subprocess
import time

from pathlib import Path

import streamlit as st

from src.reasoning.answer_generator import DB_PATH
from src.ui.evidence import render_document


UPLOAD_DIR = Path("data/uploads")


def get_statistics():

    with sqlite3.connect(DB_PATH) as conn:

        statistics = {}

        for table in [
            "documents",
            "entities",
            "relationships",
            "chunks"
        ]:

            statistics[table] = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

        statistics["duplicates"] = conn.execute(
            """
            SELECT COUNT(*)
            FROM documents
            WHERE duplicate_of IS NOT NULL
            """
        ).fetchone()[0]

    return statistics


def run_command(arguments):

    environment = os.environ.copy()

    environment["SUPPLYTRACE_DB"] = str(
        Path(DB_PATH).resolve()
    )

    environment["PYTHONUTF8"] = "1"

    result = subprocess.run(
        [sys.executable] + arguments,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=environment
    )

    output = result.stdout + "\n" + result.stderr

    return result.returncode, output


def save_upload(uploaded_file):

    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    content = uploaded_file.getvalue()

    digest = hashlib.sha256(
        content
    ).hexdigest()[:16]

    filename = Path(uploaded_file.name).name

    destination = UPLOAD_DIR / (
        f"{digest}_{filename}"
    )

    destination.write_bytes(content)

    return destination


def process_uploads(uploaded_files):

    before = get_statistics()

    start = time.perf_counter()

    logs = []

    commands = []

    for uploaded_file in uploaded_files:

        path = save_upload(uploaded_file)

        commands.append((
            f"Ingest {uploaded_file.name}",
            [
                "src/ingest.py",
                "--input", str(path),
                "--db", str(DB_PATH),
                "--source-name", "User upload",
                "--source-type", "auto"
            ]
        ))

    commands.extend([
        (
            "Incremental entity extraction",
            [
                "src/extraction/process_entities.py",
                "--all"
            ]
        ),
        (
            "Incremental relationship extraction",
            [
                "src/extraction/process_relationships.py",
                "--all"
            ]
        ),
        (
            "Incremental chunk processing",
            [
                "src/retrieval/indexing.py",
                "chunks",
                "--all"
            ]
        ),
        (
            "Incremental embedding indexing",
            [
                "src/retrieval/indexing.py",
                "embeddings"
            ]
        )
    ])

    progress = st.progress(0)

    status = st.empty()

    for index, (label, arguments) in enumerate(
        commands, 1
    ):

        status.info(f"Processing: {label}")

        returncode, output = run_command(arguments)

        logs.append({
            "stage": label,
            "returncode": returncode,
            "output": output
        })

        st.session_state["upload_logs"] = logs

        if returncode != 0:

            status.error(f"Failed: {label}")

            st.error(
                "Processing stopped. Earlier stages may "
                "already have modified the database. "
                "Resolve the error and retry before "
                "running new investigations."
            )

            return None

        progress.progress(
            index / len(commands)
        )

    after = get_statistics()

    status.success("Document processing completed.")

    return {
        "before": before,
        "after": after,
        "changes": {
            key: after[key] - before[key]
            for key in before
        },
        "runtime_seconds": (
            time.perf_counter() - start
        )
    }


def render_document_explorer():

    st.subheader("Document explorer")

    with sqlite3.connect(DB_PATH) as conn:

        conn.row_factory = sqlite3.Row

        source_types = [
            row[0]
            for row in conn.execute(
                """
                SELECT DISTINCT source_type
                FROM documents
                ORDER BY source_type
                """
            ).fetchall()
        ]

        source = st.selectbox(
            "Source type",
            ["All"] + source_types
        )

        search = st.text_input(
            "Search documents",
            placeholder="Drug name, company or recall number"
        )

        uploaded_only = st.checkbox(
            "Show uploaded documents only"
        )

        query = """
            SELECT document_id, title, source_type,
                   source_name, published_at
            FROM documents
            WHERE duplicate_of IS NULL
        """

        parameters = []

        if source != "All":

            query += " AND source_type = ?"

            parameters.append(source)

        if search.strip():

            query += """
                AND (title LIKE ? OR text LIKE ?)
            """

            term = f"%{search.strip()}%"

            parameters.extend([term, term])

        if uploaded_only:

            query += " AND source_name = ?"

            parameters.append("User upload")

        query += """
            ORDER BY retrieved_at DESC
            LIMIT 50
        """

        rows = [
            dict(row)
            for row in conn.execute(
                query, parameters
            ).fetchall()
        ]

    st.caption(
        f"Showing {len(rows)} matching records "
        "(maximum 50)."
    )

    if not rows:

        st.info("No matching documents found.")

        return

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True
    )

    selected = st.selectbox(
        "Inspect a document",
        options=range(len(rows)),
        format_func=lambda i: (
            f"{i + 1}. "
            f"{rows[i]['title'][:100]}"
        )
    )

    render_document(
        rows[selected]["document_id"]
    )


def render_document_management():

    st.header("Document Management")

    st.caption(
        "Upload, classify, process and inspect "
        "investigation documents."
    )

    st.subheader("Upload new documents")

    uploaded_files = st.file_uploader(
        "Select documents",
        type=["pdf", "txt", "json", "csv", "html"],
        accept_multiple_files=True
    )

    st.info(
        "Existing documents and embeddings are reused "
        "where possible. Uploaded documents are "
        "automatically classified."
    )

    if st.button(
        "Process and index documents",
        type="primary",
        use_container_width=True,
        disabled=not uploaded_files
    ):

        st.session_state.pop("upload_summary", None)

        st.session_state.pop("investigation_result", None)

        st.session_state["index_update_pending"] = True

        # Release cached retrieval resources before
        # updating the embedding files.

        st.cache_resource.clear()
        st.cache_data.clear()

        try:

            summary = process_uploads(uploaded_files)

            if summary is not None:

                st.session_state["upload_summary"] = summary

                st.session_state["index_update_pending"] = False

                st.cache_resource.clear()
                st.cache_data.clear()

                st.rerun()

        except Exception as error:

            st.error(f"Processing failed: {error}")

    summary = st.session_state.get("upload_summary")

    if summary:

        st.success(
            "Documents processed and retrieval "
            "resources refreshed."
        )

        changes = summary["changes"]

        columns = st.columns(3)

        columns[0].metric(
            "Document change",
            changes["documents"]
        )

        columns[1].metric(
            "New entities",
            changes["entities"]
        )

        columns[2].metric(
            "New relationships",
            changes["relationships"]
        )

        columns = st.columns(3)

        columns[0].metric(
            "New chunks",
            changes["chunks"]
        )

        columns[1].metric(
            "Duplicate change",
            changes["duplicates"]
        )

        columns[2].metric(
            "Processing time",
            f"{summary['runtime_seconds']:.1f} s"
        )

    logs = st.session_state.get("upload_logs", [])

    if logs:

        with st.expander("Processing logs"):

            for log in logs:

                st.markdown(
                    f"**{log['stage']}**"
                )

                st.caption(
                    f"Exit code: {log['returncode']}"
                )

                st.code(
                    log["output"],
                    language="text"
                )

    st.divider()

    render_document_explorer()
