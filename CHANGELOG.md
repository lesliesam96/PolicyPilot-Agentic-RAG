# Changelog

Notable changes to PolicyPilot, newest first.

## 2026-12 — Quality gate and interface

- Test suite grew from 14 to 27 tests: SEC client, an end-to-end test on a real temporary
  Chroma store, the Streamlit page driven headlessly, and regressions for the empty-answer
  retry and invented tickers.
- Added `CONTRIBUTING.md` and a pre-commit configuration (ruff and file hygiene checks).
- Design plan rewritten as a short decisions record plus a phase-by-phase set-up plan.
- README condensed; full detail moved to `docs/ARCHITECTURE.md`.
- Quality gate in CI now uses thresholds set from the measured baseline on 47 golden
  questions (citations 0.90, safety 0.95, relevance 0.85, groundedness 0.60; lowered from 0.70 after a run scored 0.68 on unchanged code,
  since judge scores vary by a few points between runs).
- Streamlit interface redesigned for non-technical readers: plain-language status badges,
  evidence panel, suggested questions, short "How does it work?" section.
- Fixed false refusals when the reasoning model returned an empty answer: larger token
  budget and one retry.
- Documentation aligned with the real deployment resource names.

## 2026-11 — Evaluation and governance

- MLflow tracking points at the Databricks workspace in CI, so the Databricks-hosted
  judges (safety, relevance, groundedness) run and return scores.
- Citation gate normalizes fullwidth brackets (`【1】`) before checking, which removed
  false refusals of valid answers.
- Evaluation vector-store wrapper passes the ticker filter through.
- Quality gate added to the evaluation: CI fails when a metric drops below its minimum.
- CI split into `lint-and-test` and `agent-eval`; SEC contact comes from a secret.
- Deployed to Azure Databricks (Unity Catalog, Vector Search, Unity Gateway, Databricks
  App) with GitHub Actions over OIDC and Azure Key Vault; evidence added to the README.

## 2026-11 — Initial version

- Local agentic RAG over SEC 10-K filings (LangGraph: plan, retrieve, answer, verify),
  Chroma vector store, Groq model, Streamlit UI.
