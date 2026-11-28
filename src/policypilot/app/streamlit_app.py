"""PolicyPilot chat UI. Local: `streamlit run src/policypilot/app/streamlit_app.py`.
In production this becomes the Databricks App (see resources/apps.yml) — same code,
deployed behind an app service principal with on-behalf-of-user auth.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from policypilot.agent.graph import ask
from policypilot.agent.llm import get_llm_client
from policypilot.config import DEFAULT_TICKERS, get_settings
from policypilot.ingestion.pipeline import get_vector_store

st.set_page_config(page_title="PolicyPilot", page_icon=":material/balance:")

SUGGESTIONS = {
    "Apple: main risks": "What are Apple's main risk factors?",
    "Microsoft: revenue drivers": "What drives Microsoft's revenue growth?",
    "JPMorgan: credit risk": "How does JPMorgan describe its credit risk?",
    "Tesla: supply chain": "What supply chain risks does Tesla mention?",
}
AVATARS = {"user": ":material/person:", "assistant": ":material/balance:"}


@st.cache_resource
def _load_backend():
    settings = get_settings()
    # Only local mode needs a raw Groq key; deployed mode reaches Groq through the Unity
    # Gateway model service using the App's own credentials, so no key exists there.
    if settings.is_local and not settings.groq_api_key:
        return None, None, settings
    return get_llm_client(), get_vector_store(), settings


def _render_sources(results) -> None:
    """Map each [n] citation in the answer back to the filing it actually came from."""
    if not results:
        return
    with st.expander(f"Evidence: {len(results)} passages", icon=":material/menu_book:"):
        st.caption("The numbers [1], [2]... in the answer match the passages below.")
        for i, r in enumerate(results, start=1):
            m = r.metadata or {}
            with st.container(border=True):
                st.markdown(
                    f"**[{i}] {m.get('company', 'Unknown')}** · annual report (10-K) "
                    f"filed {m.get('filing_date', 'unknown date')}"
                )
                st.caption(r.text[:300] + ("…" if len(r.text) > 300 else ""))
                st.caption(f"SEC accession number: {m.get('accession_number', 'unknown')}")


def _render_status(grounded: bool) -> None:
    if grounded:
        st.badge("Backed by SEC filings", icon=":material/verified:", color="green")
    else:
        st.badge(
            "Declined: no source found, so no guess",
            icon=":material/gpp_maybe:",
            color="orange",
        )


llm, store, settings = _load_backend()

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.subheader("About")
    st.write(
        "An AI assistant that answers questions about public companies' annual "
        "reports, and **shows its sources**."
    )
    st.caption("Built with LangGraph, Databricks Vector Search, MLflow and Unity Catalog.")
    st.subheader("Environment")
    st.badge(
        "Local" if settings.is_local else "Azure Databricks",
        icon=":material/laptop_mac:" if settings.is_local else ":material/cloud:",
        color="blue",
    )
    if st.button(
        "New conversation",
        icon=":material/restart_alt:",
        disabled=not st.session_state.history,
    ):
        st.session_state.history = []
        st.rerun()

st.title("PolicyPilot")
st.subheader(
    "Ask about a company's annual report. "
    "Get a sourced answer, or an honest 'I don't know'."
)

if llm is None:
    st.error(
        "GROQ_API_KEY is not set. Copy .env.example to .env and add your key, then restart.",
        icon=":material/error:",
    )
    st.stop()

with st.expander(
    "How does it work?",
    icon=":material/lightbulb:",
    expanded=not st.session_state.history,
):
    c1, c2, c3 = st.columns(3)
    with c1.container(border=True):
        st.markdown("**1. Find**")
        st.caption("Searches the official annual reports (SEC 10-K) of 20 US companies.")
    with c2.container(border=True):
        st.markdown("**2. Answer**")
        st.caption("An AI model writes the answer using only the passages it found.")
    with c3.container(border=True):
        st.markdown("**3. Verify**")
        st.caption("A check rejects any answer without a citation. No source, no answer.")
    st.caption("Companies covered: " + ", ".join(DEFAULT_TICKERS))

for turn in st.session_state.history:
    with st.chat_message(turn["role"], avatar=AVATARS[turn["role"]]):
        st.markdown(turn["content"])
        if turn["role"] == "assistant":
            _render_status(turn.get("grounded", False))
            _render_sources(turn.get("sources"))

question = st.chat_input("Ask a question about the filings...", submit_mode="disable")

if not st.session_state.history and not question:
    st.caption("Not sure what to ask? Try one of these:")
    picked = st.pills("Suggestions", list(SUGGESTIONS), label_visibility="collapsed")
    if picked:
        question = SUGGESTIONS[picked]

if question:
    st.session_state.history.append({"role": "user", "content": question})
    with st.chat_message("user", avatar=AVATARS["user"]):
        st.markdown(question)

    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        with st.spinner("Searching the filings..."):
            result = ask(llm, store, question)
        answer = result["final_answer"]
        grounded = bool(result.get("grounded"))
        results = result.get("results") if grounded else None
        st.markdown(answer)
        _render_status(grounded)
        _render_sources(results)
    st.session_state.history.append(
        {"role": "assistant", "content": answer, "sources": results, "grounded": grounded}
    )
    st.rerun()
