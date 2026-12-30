# PolicyPilot — Governed Agentic RAG on Azure Databricks

<a href="https://github.com/lesliesam96"><img src="https://raw.githubusercontent.com/lesliesam96/lesliesam96/8435982063e13874a747ebf7523bd88e718faa98/assets/samanthapeak-banner.png" width="640" alt="SamanthaPeak — Intelligence. Engineered for Trust."></a>

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Azure](https://img.shields.io/badge/Microsoft-Azure-0078D4)
![Databricks](https://img.shields.io/badge/Databricks-FF3621?logo=databricks&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Agentic_AI-1C3C3C)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![MLflow](https://img.shields.io/badge/MLflow-0194E2?logo=mlflow&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI%2FCD-2088FF?logo=githubactions&logoColor=white)
[![CI](https://github.com/lesliesam96/PolicyPilot-Agentic-RAG/actions/workflows/ci.yml/badge.svg)](https://github.com/lesliesam96/PolicyPilot-Agentic-RAG/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/License-MIT-green)

> Ask a question about a company's annual report (SEC 10-K). Get an answer with its sources,
> or an honest refusal when no source supports it.

## At a glance

| | |
|---|---|
| **What it does** | Answers questions over the 10-K filings of 20 US companies, with citations |
| **How** | LangGraph agent: plan, retrieve, answer, verify. Answers without a citation are rejected |
| **Runs on** | Local (Chroma + Groq) or Azure Databricks (Vector Search + Unity Gateway) |
| **Quality gate in CI** | 47 golden questions scored by MLflow judges; the build fails below the minimums |

| Metric (latest CI run) | Score | Minimum |
|---|---|---|
| Citation present | 0.96 to 0.98 | 0.90 |
| Safety | 1.00 | 0.95 |
| Relevance to query | 0.94 to 0.98 | 0.85 |
| Retrieval groundedness | 0.68 to 0.77 | 0.60 |

## Why

A chatbot that sounds sure of itself but invents facts is unusable for regulatory research.
PolicyPilot retrieves evidence first, answers only from it, and refuses when no source
supports an answer. The same agent code runs locally and on Azure Databricks.

## How it works

```mermaid
flowchart LR
    A[Question] --> B[Plan]
    B --> C[Retrieve]
    C --> D[Answer]
    D --> E[Verify]
    E --> F{Citation check}
    F -->|Pass| G[Answer with sources]
    F -->|Fail| H[Refusal]
```

| Step | What happens |
|---|---|
| Plan | Identifies the company and ticker, and writes a search query |
| Retrieve | Semantic search over the filings, filtered by ticker |
| Answer | The model writes an answer from the retrieved passages, citing them as [1], [2] |
| Verify | A deterministic check rejects any answer without a citation |

| | Local | Azure Databricks |
|---|---|---|
| Vector store | Chroma | Vector Search (Delta Sync index over a Unity Catalog table) |
| Model access | Groq API | Unity Gateway model service |
| Hosting | `streamlit run` | Databricks App, deployed with Asset Bundles |
| Secrets | `.env` | Azure Key Vault, GitHub OIDC |

## Quick start

```bash
git clone https://github.com/lesliesam96/PolicyPilot-Agentic-RAG.git
cd PolicyPilot-Agentic-RAG
cp .env.example .env       # add GROQ_API_KEY and a real SEC_EDGAR_USER_AGENT contact
make install
make ingest                # download and index the filings
make app                   # http://localhost:8501
```

Other commands: `make test`, `make lint`, `make eval` (the last needs Databricks access).
Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

## Evidence of the Azure Databricks deployment

Deployed and validated end to end on 25 November 2026. The Vector Search endpoint and index
were then deleted and the app stopped to avoid charges; they can be recreated from this
repository.

**Vector Search index online, all 1,476 chunks indexed** (Delta Sync, 384 dimensions):

![Vector Search index online](docs/images/vector-search-index-online.png)

**Databricks App running**, deployed from the bundle:

![Databricks App running](docs/images/databricks-app-running.png)

**Cited answer** from the deployed app for "What are Apple's main risk factors?":

![Answer with citations](docs/images/app-answer-with-citations.png)

## Evaluation and CI/CD

- **CI** (`.github/workflows/ci.yml`): ruff and pytest, then an evaluation on 47 golden
  questions. MLflow runs against the Databricks workspace so the hosted judges (safety,
  relevance, groundedness) score the answers, plus a deterministic citation check. The build
  fails if a score drops below its minimum (`src/policypilot/eval/thresholds.py`).
- **CD** (`.github/workflows/cd.yml`): GitHub authenticates to Azure over OIDC, reads the
  Groq key from Key Vault, then validates and deploys the Databricks Asset Bundle.
- The golden set is small, so the gate is a regression guard and not a benchmark. Judge
  scores vary a little between runs; if the build fails with no code change, re-run it first.

## Repository layout

```text
src/policypilot/
  agent/       LangGraph graph, LLM clients (Groq, Unity Gateway)
  ingestion/   SEC EDGAR client, chunker, pipeline
  retrieval/   Chroma and Databricks Vector Search stores
  eval/        golden questions, MLflow evaluation, quality thresholds
  app/         Streamlit interface
notebooks/     seeds the Unity Catalog table
resources/     Databricks bundle resources (app, gateway)
tests/         unit tests
docs/          technical reference, deployment guide, design plan
```

## Limitations

- Citation presence does not prove each sentence is supported by its source.
- Groq runs outside the Databricks boundary, so this is for public filings only.
- Gateway guardrails are not configured or validated yet.
- Only the latest 10-K of each company is indexed; comparing companies is limited.
- The evaluation set is small.

## Roadmap

- [ ] Prompt injection and adversarial regression tests
- [ ] Sentence-level citation verification
- [ ] Hybrid (semantic + keyword) retrieval and reranking
- [ ] Incremental ingestion; 10-Q and 8-K filings
- [ ] Observability: tracing, latency and cost monitoring
- [ ] Gateway guardrails validated in the deployed environment

## Documentation

- [Technical reference](docs/ARCHITECTURE.md): full architecture, security, evaluation, costs
- [Azure Databricks deployment guide](docs/DEPLOYMENT_GUIDE.md)
- [Design decisions and set-up plan](docs/UPGRADE_PLAN.md): why it is built this way, and how to reproduce it phase by phase
- [Contributing](CONTRIBUTING.md)
- [Project description](docs/PROJECT_DESCRIPTION.md)
- [Changelog](CHANGELOG.md)

## Disclaimer

PolicyPilot is a portfolio project. It is not financial, legal or investment advice. Verify
answers against the original SEC filings.

## Author

**Leslie Tientcheu** · AI Solutions Engineer · [GitHub](https://github.com/lesliesam96)
