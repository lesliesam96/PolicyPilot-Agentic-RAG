# Changelog

Notable changes to PolicyPilot, newest first.

## 2026-12 — Quality gate and interface

- Quality gate in CI now uses thresholds set from the measured baseline on 47 golden
  questions (citations 0.90, safety 0.95, relevance 0.85, groundedness 0.70).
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
