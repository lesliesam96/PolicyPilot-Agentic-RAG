import pytest

from policypilot.ingestion.edgar_client import EdgarClient


class _Resp:
    def __init__(self, payload=None, text=""):
        self._payload = payload
        self.text = text

    def json(self):
        return self._payload


@pytest.fixture
def client(monkeypatch):
    c = EdgarClient(user_agent="tests contact@example.com")
    return c, monkeypatch


def _serve(monkeypatch, response):
    monkeypatch.setattr(EdgarClient, "_get", lambda self, url: response)


def test_cik_lookup_is_case_insensitive(client):
    c, mp = client
    _serve(mp, _Resp({"0": {"ticker": "AAPL", "cik_str": 320193}}))
    assert c.get_cik_for_ticker("aapl") == 320193


def test_cik_lookup_raises_for_unknown_ticker(client):
    c, mp = client
    _serve(mp, _Resp({"0": {"ticker": "AAPL", "cik_str": 320193}}))
    with pytest.raises(ValueError, match="ZZZZ"):
        c.get_cik_for_ticker("ZZZZ")


def _submissions(forms):
    return {
        "name": "Apple Inc.",
        "filings": {
            "recent": {
                "form": forms,
                "accessionNumber": [f"acc-{i}" for i in range(len(forms))],
                "primaryDocument": [f"doc{i}.htm" for i in range(len(forms))],
                "filingDate": [f"2026-0{i + 1}-01" for i in range(len(forms))],
            }
        },
    }


def test_recent_10k_skips_other_form_types(client):
    c, mp = client
    _serve(mp, _Resp(_submissions(["8-K", "10-Q", "10-K"])))
    filing = c.get_recent_10k(320193)
    assert filing["accession_number"] == "acc-2"
    assert filing["company"] == "Apple Inc."


def test_recent_10k_raises_when_none_found(client):
    c, mp = client
    _serve(mp, _Resp(_submissions(["8-K", "10-Q"])))
    with pytest.raises(ValueError, match="No 10-K"):
        c.get_recent_10k(320193)


def test_download_strips_scripts_styles_and_blank_lines(client):
    c, mp = client
    html = (
        "<html><style>p{}</style><script>alert(1)</script>"
        "<body><p>First line</p>\n\n<p>  Second line  </p></body></html>"
    )
    _serve(mp, _Resp(text=html))
    filing = {"cik": 1, "accession_number": "0001-23-4", "primary_document": "a.htm"}

    text = c.download_filing_text(filing)

    assert text == "First line\nSecond line"
