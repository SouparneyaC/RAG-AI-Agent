import os
import time
from pathlib import Path

import inngest
import requests
import streamlit as st
from dotenv import load_dotenv

from custom_type import (
    APP_ID,
    DEFAULT_TOP_K,
    INGEST_EVENT,
    QUERY_EVENT,
    RAGQueryResult,
    RAGUpsertResult,
)

load_dotenv()
st.set_page_config(page_title="RAG Ingest PDF", page_icon="📄", layout="centered")


@st.cache_resource
def get_inngest_client() -> inngest.Inngest:
    return inngest.Inngest(app_id=APP_ID, is_production=False)


def save_uploaded_pdf(file) -> Path:
    uploads_dir = Path("uploads")
    uploads_dir.mkdir(parents=True, exist_ok=True)
    file_path = uploads_dir / Path(file.name).name
    file_path.write_bytes(file.getbuffer())
    return file_path.resolve()


def send_event(event: inngest.Event) -> str:
    try:
        event_ids = get_inngest_client().send_sync(event)
    except Exception as exc:
        raise RuntimeError("Could not send the event. Is Inngest running?") from exc
    if not event_ids:
        raise RuntimeError("Inngest did not return an event ID.")
    return event_ids[0]


def _inngest_api_base() -> str:
    # Local dev server default; configurable via env
    return os.getenv("INNGEST_API_BASE", "http://127.0.0.1:8288/v1")


def fetch_runs(event_id: str) -> list[dict]:
    url = f"{_inngest_api_base()}/events/{event_id}/runs"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    return data.get("data", [])


def wait_for_run_output(
    event_id: str, timeout_s: float = 120.0, poll_interval_s: float = 0.5
) -> dict:
    start = time.monotonic()
    last_status = None
    while True:
        runs = fetch_runs(event_id)
        if runs:
            run = runs[0]
            status = run.get("status")
            last_status = status or last_status
            if status in ("Completed", "Succeeded", "Success", "Finished"):
                return run.get("output") or {}
            if status in ("Failed", "Cancelled"):
                raise RuntimeError(f"Function run {status}")
        if time.monotonic() - start > timeout_s:
            raise TimeoutError(
                f"Timed out waiting for run output (last status: {last_status})"
            )
        time.sleep(poll_interval_s)


st.title("Upload a PDF to Ingest")
uploaded = st.file_uploader("Choose a PDF", type=["pdf"])

if st.button("Ingest PDF", disabled=uploaded is None) and uploaded is not None:
    try:
        with st.spinner("Saving PDF and indexing passages..."):
            path = save_uploaded_pdf(uploaded)
            event_id = send_event(
                inngest.Event(
                    name=INGEST_EVENT,
                    data={"pdf_path": str(path), "source_id": path.name},
                )
            )
            ingestion = RAGUpsertResult.model_validate(wait_for_run_output(event_id))
        if ingestion.ingested:
            st.success(f"Indexed {ingestion.ingested} passages from {path.name}.")
        else:
            st.warning("No readable text was found in this PDF.")
    except (OSError, RuntimeError, ValueError) as exc:
        st.error(
            f"Could not confirm ingestion. Check Inngest Runs before retrying. {exc}"
        )


st.divider()
st.title("Ask a question about your PDFs")
st.caption("Searches all indexed PDFs, including previously uploaded documents.")
with st.form("rag_query_form"):
    question = st.text_input("Your question")
    top_k = st.number_input(
        "How many chunks to retrieve",
        min_value=1,
        max_value=20,
        value=DEFAULT_TOP_K,
        step=1,
    )
    submitted = st.form_submit_button("Ask")

if submitted and not question.strip():
    st.warning("Enter a question first.")
elif submitted:
    try:
        with st.spinner("Searching and generating an answer..."):
            event_id = send_event(
                inngest.Event(
                    name=QUERY_EVENT,
                    data={"question": question.strip(), "top_k": int(top_k)},
                )
            )
            result = RAGQueryResult.model_validate(wait_for_run_output(event_id))
        st.subheader("Answer")
        st.write(result.answers)
        if result.sources:
            st.caption(f"Sources for {result.num_contexts} retrieved passages")
            for source in result.sources:
                st.write(f"- {source}")
    except (OSError, RuntimeError, ValueError) as exc:
        st.error(f"Could not retrieve the answer. Check Inngest Runs. {exc}")
