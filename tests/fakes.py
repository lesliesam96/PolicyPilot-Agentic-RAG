"""Test doubles shared by the agent, integration and UI tests."""

from __future__ import annotations

import json

from policypilot.retrieval.base import SearchResult


class FakeStore:
    def __init__(self, results: list[SearchResult]):
        self._results = results
        self.last_ticker: str | None = "unset"

    def upsert(self, ids, texts, metadatas):
        pass

    def search(self, query: str, k: int = 5, ticker: str | None = None) -> list[SearchResult]:
        self.last_ticker = ticker
        return self._results[:k]


class FakeLLM:
    def __init__(
        self, answer: str, search_query: str = "supply chain risk", ticker: str | None = "AAPL"
    ):
        self._answer = answer
        self._search_query = search_query
        self._ticker = ticker

    def complete(self, system: str, messages: list[dict]) -> str:
        if system.startswith("You turn a user's question"):
            return json.dumps({"search_query": self._search_query, "ticker": self._ticker})
        if system.startswith("You are PolicyPilot"):
            return self._answer
        raise AssertionError(f"Unexpected system prompt: {system[:50]!r}")


SAMPLE_RESULT = SearchResult(
    text="Apple's 10-K discusses reliance on a limited number of suppliers.",
    score=0.9,
    metadata={"company": "Apple Inc.", "filing_date": "2025-11-01", "accession_number": "acc-1"},
)
