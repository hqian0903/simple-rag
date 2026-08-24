"""Streamlit demo for the Dynamics-on-Networks Paper Analyzer."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile

import streamlit as st

from network_rag.cli import analyze_pdf


st.set_page_config(
    page_title="Dynamics-on-Networks Paper Analyzer",
    page_icon="🕸️",
    layout="wide",
)


@st.cache_resource(show_spinner="Loading embedding model...")
def load_embedding_model(model_name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def build_args(
    discipline: str,
    llm_model: str,
    chunk_size: int,
    overlap: int,
    top_k: int,
    dense_weight: float,
    evidence_only: bool,
) -> argparse.Namespace:
    return argparse.Namespace(
        discipline=discipline,
        llm_model=llm_model,
        chunk_size=chunk_size,
        overlap=overlap,
        top_k=top_k,
        dense_weight=dense_weight,
        evidence_only=evidence_only,
    )


st.title("Dynamics-on-Networks Paper Analyzer")
st.caption(
    "Extract governing equations, network operators, analytical methods, "
    "topology-dynamics relationships, and page-cited results from academic PDFs."
)

with st.sidebar:
    st.header("Analysis settings")
    discipline = st.text_input(
        "Research field",
        "complex systems, dynamical systems, and network science",
    )
    embedding_model_name = st.text_input(
        "Embedding model", "all-MiniLM-L6-v2"
    )
    llm_model = st.text_input("OpenAI model", "gpt-5-mini")
    evidence_only = st.toggle(
        "Local evidence-only mode",
        help="Skips the LLM call and saves only retrieved evidence.",
    )
    api_key = ""
    if not evidence_only:
        api_key = st.text_input(
            "OpenAI API key",
            type="password",
            help="Used only for this running process and never written to disk.",
        )
    st.subheader("Retrieval")
    top_k = st.slider("Chunks per category", 1, 15, 5)
    dense_weight = st.slider(
        "Dense retrieval weight", 0.0, 1.0, 0.65, 0.05
    )
    chunk_size = st.slider("Chunk size (words)", 150, 1000, 450, 50)
    overlap = st.slider(
        "Chunk overlap (words)", 0, min(300, chunk_size - 1), 80, 10
    )

uploaded = st.file_uploader("Upload an academic PDF", type=["pdf"])
analyze_clicked = st.button(
    "Analyze paper", type="primary", disabled=uploaded is None
)

if analyze_clicked and uploaded is not None:
    if not evidence_only and not api_key and not os.environ.get("OPENAI_API_KEY"):
        st.error("Enter an OpenAI API key or set OPENAI_API_KEY.")
        st.stop()

    if api_key:
        os.environ["OPENAI_API_KEY"] = api_key

    with tempfile.TemporaryDirectory(prefix="network-rag-") as temp_dir:
        temp_path = Path(temp_dir)
        pdf_path = temp_path / Path(uploaded.name).name
        pdf_path.write_bytes(uploaded.getvalue())
        output_dir = temp_path / "reports"
        output_dir.mkdir()
        args = build_args(
            discipline,
            llm_model,
            chunk_size,
            overlap,
            top_k,
            dense_weight,
            evidence_only,
        )
        try:
            with st.status("Analyzing paper...", expanded=True) as status:
                st.write("Loading the embedding model")
                embedding_model = load_embedding_model(embedding_model_name)
                st.write("Parsing pages and running hybrid retrieval")
                output_path = analyze_pdf(pdf_path, output_dir, embedding_model, args)
                status.update(label="Analysis complete", state="complete")

            if evidence_only:
                evidence = json.loads(output_path.read_text(encoding="utf-8"))
                st.session_state["evidence_result"] = evidence
                st.session_state.pop("report_result", None)
            else:
                json_path = output_dir / f"{pdf_path.stem}.json"
                report = json.loads(json_path.read_text(encoding="utf-8"))
                markdown = output_path.read_text(encoding="utf-8")
                st.session_state["report_result"] = report
                st.session_state["report_markdown"] = markdown
                st.session_state["report_stem"] = pdf_path.stem
                st.session_state.pop("evidence_result", None)
        except Exception as exc:
            st.exception(exc)

if "report_result" in st.session_state:
    report_tab, json_tab = st.tabs(["Research report", "Structured JSON"])
    with report_tab:
        st.markdown(st.session_state["report_markdown"])
        st.download_button(
            "Download Markdown",
            st.session_state["report_markdown"],
            file_name=f"{st.session_state['report_stem']}.md",
            mime="text/markdown",
        )
    with json_tab:
        st.json(st.session_state["report_result"])
        st.download_button(
            "Download JSON",
            json.dumps(
                st.session_state["report_result"], indent=2, ensure_ascii=False
            ),
            file_name=f"{st.session_state['report_stem']}.json",
            mime="application/json",
        )

if "evidence_result" in st.session_state:
    st.subheader("Local retrieval evidence")
    st.json(st.session_state["evidence_result"])
    st.download_button(
        "Download evidence JSON",
        json.dumps(
            st.session_state["evidence_result"], indent=2, ensure_ascii=False
        ),
        file_name="evidence.json",
        mime="application/json",
    )
