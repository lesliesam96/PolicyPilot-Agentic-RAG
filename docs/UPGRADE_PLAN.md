# Design decisions and set-up plan

Why PolicyPilot is built the way it is, and the order to build it in. Read the decisions
(sections 1 to 3) to understand the choices. Read section 4 if you want to reproduce the
deployment from a fresh copy of the repository.

## 1. Decisions at a glance

| ID | Question | Decision | Status |
|---|---|---|---|
| ADR-001 | Where do AI guardrails live? | Unity AI Gateway, not an extra LangGraph node | Gateway configured; guardrails not yet validated |
| ADR-002 | How to find the company in a question? | The existing `plan_node` returns company, ticker and query in one call | Implemented |
| ADR-003 | How to grow the corpus? | Latest 10-K of 15 to 20 companies (horizontal growth) | Implemented (20 companies) |
| ADR-004 | Which model provider? | Keep Groq (GPT-OSS-120B) behind the Gateway | Implemented |
| ADR-005 | How to gate quality? | MLflow evaluation with Databricks-hosted judges in CI | Implemented (47 questions) |
| ADR-006 | Move to Databricks Foundation Models? | Only if confidential data requires it | Deferred |

## 2. The decisions

### ADR-001: guardrails in the Gateway

**Problem.** Inputs can be hostile or off-topic: prompt injection, jailbreaks, personal data,
requests for investment advice.

**Considered.** A guard node in the LangGraph workflow (one more LLM call per question, policy
code inside the app) and a self-hosted safety model such as Shieldstral (extra infrastructure).

**Decision.** Put model access and safety policy in Unity AI Gateway, so governance stays out
of the business logic and the app never holds the Groq key. The citation check stays in the
agent: it is application logic that the Gateway cannot know about.

**Planned controls.** Prompt-injection, jailbreak, PII, content-safety, off-topic and
investment-advice detection. These are configured manually in the workspace and still need
validation (see section 5).

### ADR-002: company resolution in the planner

**Problem.** Matching only exact ticker symbols fails on "What risks does Apple disclose?".

**Decision.** `plan_node` already calls the LLM to write a search query. Its prompt lists the known
tickers and asks for the company named in the question, as a ticker or a common name, in the
same structured output, with no extra call:

```json
{"search_query": "Supply chain risks in the latest 10-K", "ticker": "AAPL"}
```

The ticker is checked against the ingested companies before use, so a made-up ticker cannot
reach retrieval and the search falls back to unfiltered. The resolved ticker filters the vector search, which stops one company's
boilerplate risk language from leaking into another's answer.

### ADR-003: grow the corpus across companies

**Considered.** More companies, historical filings, more filing types, or all three.

**Decision.** More companies, latest 10-K each. It exercises company resolution directly and
keeps the metadata schema unchanged. Historical filings and 10-Q/8-K are on the roadmap.

### ADR-004: keep Groq, add governance

**Considered.** Moving to Databricks Foundation Models (more platform-native, more migration
work) against keeping Groq behind the Gateway.

**Decision.** Keep Groq. The corpus is public SEC data, so nothing justifies the migration yet,
and the Gateway gives governance independent of the provider.

**Caveat.** Prompts and retrieved text still reach Groq. This design does not keep data inside
the Azure Databricks boundary. Revisit it before using confidential documents.

### ADR-005: evaluation as a release gate

**Problem.** Unit tests cannot tell whether answers are relevant, grounded or safe.

**Decision.** `mlflow.genai.evaluate` runs the golden questions in CI with Databricks-hosted
judges (safety, relevance, groundedness) and a deterministic citation check. CI builds a
temporary local Chroma store, so no Vector Search endpoint has to run just for evaluation.
`src/policypilot/eval/thresholds.py` holds the minimum scores and fails the job below them.

```text
PR -> ruff -> pytest -> temporary Chroma -> golden questions -> judges -> quality gate -> deploy
```

Thresholds were set just under the baseline measured in CI (citations 0.96, safety 1.00,
relevance 0.94, groundedness 0.77), then groundedness was lowered to 0.60 after a run
scored 0.68 on unchanged code. Raise thresholds as the golden set grows.

## 3. Target architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit app on Databricks Apps]
    UI --> P[Plan] --> R[Retrieve, filtered by ticker] --> A[Answer] --> V[Verify citations]
    V --> O[Cited answer or refusal]
    S[SEC EDGAR] --> I[Ingestion] --> UC[Unity Catalog Delta table] --> VS[Vector Search]
    VS --> R
    P <--> GW[Unity AI Gateway]
    A <--> GW
    GW <--> LLM[Groq GPT-OSS-120B]
    KV[Azure Key Vault] -.-> GW
    CI[GitHub Actions CI] --> EV[MLflow evaluation] --> QG[Quality gate] --> CD[GitHub Actions CD] --> UI
```

Local mode swaps Vector Search for Chroma and calls Groq directly; the agent code is the same.

## 4. Set-up plan, from a fresh copy to deployed

Do the phases in order. Each ends with a check. Commands and SQL are in the
[deployment guide](DEPLOYMENT_GUIDE.md).

### Phase 1: run it locally

1. `make install`, then copy `.env.example` to `.env` and set `GROQ_API_KEY` and a real
   `SEC_EDGAR_USER_AGENT` (SEC rejects anonymous requests).
2. `make ingest` downloads and indexes the 20 filings into `data/chroma/`.
3. `make app` and ask "What are Apple's main risk factors?".

*Check:* a cited answer, and a refusal for "What is the weather in Paris?". `make test` passes.

### Phase 2: evaluation in CI

1. Create an Azure resource group, a Databricks workspace (Premium) and a Key Vault holding
   `groq-api-key`.
2. Register a Microsoft Entra application with GitHub federated credentials for the `dev` and
   `ci` GitHub environments. There are no stored passwords.
3. In GitHub, add the secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`,
   `DATABRICKS_HOST`, `GROQ_API_KEY` and `SEC_EDGAR_USER_AGENT` to the `ci` environment, and
   `KEY_VAULT_NAME` to `dev`.
4. Push. The `agent-eval` job should print four scores and "Quality gate passed".

*Check:* CI is green and the scores are at or above `thresholds.py`.

### Phase 3: governed cloud deployment

1. Create the Unity Catalog catalog, the `filings` schema and the Delta `chunks` table with
   change data feed on. Seed it with `notebooks/seed_chunks_table.py`.
2. Set the catalog, workspace host and admin user in `databricks.yml`.
3. Grant the deployment principal access, then run the `cd` workflow (target `dev`). It
   deploys the Gateway provider and model service and the Databricks App. The first run can
   fail on a Gateway creation-order race; re-run it.
4. Create the Vector Search endpoint and a Delta Sync index over the table, then grant the
   app's service principal `SELECT` on the table and index.
5. Start the app and ask the same two questions as in Phase 1.

*Check:* a cited answer from the deployed app. Then delete the index and endpoint and stop the
app to avoid charges (Vector Search and app compute bill by the hour).

## 5. Known gaps and risks

| Gap or risk | Effect | Next step |
|---|---|---|
| Gateway guardrails not validated | Policy regressions would go unnoticed | Configure them and add deployed smoke tests |
| Citation presence is checked, not entailment | An unsupported claim can carry a citation | Sentence-level verification |
| Groq is outside the Databricks boundary | Not suitable for confidential data | Foundation Models (ADR-006) |
| Small golden set (47 questions) | The gate is a regression guard, not a benchmark | Grow it with the corpus |
| Judge scores vary between runs | CI can fail with no code change | Re-run once; lower a threshold only with evidence |
| Local mode has no Gateway policies | Unfiltered model calls | Use local mode on trusted machines only |
| Cloud cost | Hourly billing while resources exist | Budget alerts; delete what you are not using |

## 6. Future work

Adversarial and prompt-injection tests, sentence-level citation checks, hybrid retrieval with
reranking, incremental ingestion, historical filings and 10-Q/8-K, tracing and cost
monitoring, model fallback, and Foundation Models for restricted data.

## 7. Principles

Security by design and least privilege. Interchangeable components behind small interfaces.
Reproducible deployments. Evaluation before release. Cost awareness. Trade-offs written down.
