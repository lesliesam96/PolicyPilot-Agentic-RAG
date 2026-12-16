from policypilot.agent.graph import REFUSAL_MESSAGE, ask
from tests.fakes import SAMPLE_RESULT, FakeLLM, FakeStore


def test_agent_returns_grounded_answer_with_citation():
    store = FakeStore([SAMPLE_RESULT])
    llm = FakeLLM(answer="Apple discloses supplier concentration risk [1].")

    result = ask(llm, store, "What supply chain risks does Apple disclose?")

    assert result["grounded"] is True
    assert result["final_answer"] == "Apple discloses supplier concentration risk [1]."


def test_agent_refuses_when_answer_has_no_citation():
    store = FakeStore([SAMPLE_RESULT])
    llm = FakeLLM(answer="Apple discloses supplier concentration risk.")  # no [1]

    result = ask(llm, store, "What supply chain risks does Apple disclose?")

    assert result["grounded"] is False
    assert result["final_answer"] == REFUSAL_MESSAGE


def test_agent_refuses_when_no_results_retrieved():
    store = FakeStore([])
    llm = FakeLLM(answer="This should never be returned [1].", ticker=None)

    result = ask(llm, store, "What is the capital of France?")

    assert result["grounded"] is False
    assert result["final_answer"] == REFUSAL_MESSAGE
    assert store.last_ticker is None


def test_agent_scopes_retrieval_to_resolved_ticker():
    """Regression test: the plan step resolving a ticker must actually reach the vector
    search call — otherwise retrieval can return another company's chunks entirely, which
    is exactly what happened in production once the corpus grew past a handful of tickers."""
    store = FakeStore([SAMPLE_RESULT])
    llm = FakeLLM(answer="Apple discloses supplier concentration risk [1].", ticker="AAPL")

    ask(llm, store, "What supply chain risks does Apple disclose?")

    assert store.last_ticker == "AAPL"


def test_normalize_citations_converts_fullwidth_brackets():
    from policypilot.agent.graph import CITATION_RE, normalize_citations

    assert normalize_citations("Filed on February 5, 2026【1】.") == "Filed on February 5, 2026[1]."
    assert normalize_citations("See ［2］ and [3].") == "See [2] and [3]."
    assert CITATION_RE.search(normalize_citations("Done【12】"))
    assert normalize_citations("No citation here.") == "No citation here."


class _FlakyLLM(FakeLLM):
    """Returns an empty answer for the first `empty_calls` answer requests, like a reasoning
    model that spends its whole token budget thinking."""

    def __init__(self, empty_calls: int, **kwargs):
        super().__init__(**kwargs)
        self.empty_calls = empty_calls
        self.answer_calls = 0

    def complete(self, system: str, messages: list[dict]) -> str:
        if system.startswith("You are PolicyPilot"):
            self.answer_calls += 1
            if self.answer_calls <= self.empty_calls:
                return ""
        return super().complete(system, messages)


def test_agent_retries_once_when_the_model_returns_an_empty_answer():
    llm = _FlakyLLM(empty_calls=1, answer="Apple discloses supplier risk [1].")

    result = ask(llm, FakeStore([SAMPLE_RESULT]), "What supply chain risks does Apple disclose?")

    assert llm.answer_calls == 2
    assert result["grounded"] is True


def test_agent_refuses_when_the_model_keeps_returning_nothing():
    llm = _FlakyLLM(empty_calls=5, answer="never used [1]")

    result = ask(llm, FakeStore([SAMPLE_RESULT]), "What supply chain risks does Apple disclose?")

    assert llm.answer_calls == 2  # one try plus a single retry, not a loop
    assert result["final_answer"] == REFUSAL_MESSAGE


def test_agent_ignores_a_ticker_that_is_not_in_the_corpus():
    """The planner LLM can invent a ticker. It must not reach the vector search filter."""
    store = FakeStore([SAMPLE_RESULT])
    llm = FakeLLM(answer="Some answer [1].", ticker="ZZZZ")

    ask(llm, store, "What does Zed Corp disclose?")

    assert store.last_ticker is None
