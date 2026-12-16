"""End to end on a real (temporary) Chroma store: filing text -> chunks -> index -> agent.

Only the LLM is faked. This catches wiring bugs between the chunker, the vector store and
the agent that the unit tests on each piece cannot see.
"""

from policypilot.agent.graph import REFUSAL_MESSAGE, ask
from policypilot.ingestion.chunker import chunk_filing
from policypilot.retrieval.local_chroma import LocalChromaVectorStore
from tests.fakes import FakeLLM

FILINGS = {
    "AAPL": ("Apple Inc.", "Apple relies on a limited number of suppliers for components. " * 40),
    "NVDA": ("NVIDIA Corp.", "NVIDIA depends on foundry partners for chip manufacturing. " * 40),
}


def _build_store(tmp_path):
    store = LocalChromaVectorStore(persist_dir=str(tmp_path))
    for ticker, (company, text) in FILINGS.items():
        filing = {
            "company": company,
            "filing_date": "2026-01-01",
            "accession_number": f"acc-{ticker}",
        }
        chunks = chunk_filing(ticker, filing, text)
        store.upsert(
            ids=[c.id for c in chunks],
            texts=[c.text for c in chunks],
            metadatas=[
                {
                    "ticker": c.ticker,
                    "company": c.company,
                    "filing_date": c.filing_date,
                    "accession_number": c.accession_number,
                }
                for c in chunks
            ],
        )
    return store


def test_answer_cites_only_the_requested_company(tmp_path):
    store = _build_store(tmp_path)
    llm = FakeLLM(answer="Suppliers are a concentrated risk [1].", ticker="AAPL")

    result = ask(llm, store, "What supplier risks does Apple disclose?")

    assert result["grounded"] is True
    assert {r.metadata["ticker"] for r in result["results"]} == {"AAPL"}
    assert result["results"][0].metadata["company"] == "Apple Inc."


def test_uncited_answer_is_refused_even_with_good_retrieval(tmp_path):
    store = _build_store(tmp_path)
    llm = FakeLLM(answer="Suppliers are a concentrated risk.", ticker="NVDA")

    result = ask(llm, store, "What does NVIDIA say about manufacturing?")

    assert result["grounded"] is False
    assert result["final_answer"] == REFUSAL_MESSAGE
