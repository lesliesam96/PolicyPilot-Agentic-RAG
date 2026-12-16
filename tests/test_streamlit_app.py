"""Drives the Streamlit page headlessly with Streamlit's AppTest and a fake backend."""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.fakes import SAMPLE_RESULT, FakeLLM, FakeStore

APP = str(Path(__file__).resolve().parents[1] / "src/policypilot/app/streamlit_app.py")


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("PP_ENV", "local")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    st.cache_resource.clear()


def _patch_backend(monkeypatch, answer, results):
    monkeypatch.setattr(
        "policypilot.agent.llm.get_llm_client", lambda: FakeLLM(answer=answer, ticker="AAPL")
    )
    monkeypatch.setattr(
        "policypilot.ingestion.pipeline.get_vector_store", lambda: FakeStore(results)
    )


def _badges(at):
    return [m.value for m in at.markdown if "badge" in m.value]


def test_page_loads_with_suggestions_and_no_errors(app, monkeypatch):
    _patch_backend(monkeypatch, "irrelevant [1]", [SAMPLE_RESULT])

    at = AppTest.from_file(APP, default_timeout=60).run()

    assert not at.exception
    assert at.title[0].value == "PolicyPilot"


def test_cited_answer_shows_the_grounded_badge(app, monkeypatch):
    _patch_backend(monkeypatch, "Apple relies on few suppliers [1].", [SAMPLE_RESULT])

    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("What supply chain risks does Apple disclose?").run()

    assert not at.exception
    assert any("Backed by SEC filings" in b for b in _badges(at))


def test_uncited_answer_shows_the_refusal_badge(app, monkeypatch):
    _patch_backend(monkeypatch, "Apple relies on few suppliers.", [SAMPLE_RESULT])

    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("What supply chain risks does Apple disclose?").run()

    assert not at.exception
    assert any("Declined" in b for b in _badges(at))
