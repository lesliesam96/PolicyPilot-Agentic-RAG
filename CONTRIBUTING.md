# Contributing

Thanks for looking at PolicyPilot. This is a small project, so the process is short.

## Set up

```bash
make install          # uv sync with the dev and eval extras
cp .env.example .env  # add GROQ_API_KEY and a real SEC_EDGAR_USER_AGENT contact
make ingest           # index the filings locally (first run downloads them)
```

Optional, recommended: run the checks automatically before each commit.

```bash
uv tool install pre-commit
pre-commit install
```

## Before you open a pull request

```bash
make lint   # ruff
make test   # pytest
```

Both run in CI on every push. The `agent-eval` CI job also scores 47 golden questions with
MLflow judges and fails if quality drops below the minimums in
`src/policypilot/eval/thresholds.py`. Judge scores vary a little between runs, so if that job
fails with no related code change, re-run it once before investigating.

## Guidelines

- Keep the agent and the vector store behind their interfaces (`LLMClient`, `VectorStore`)
  so local and Databricks modes stay interchangeable.
- Add a test with each fix. Tests use fake LLMs and stores (`tests/fakes.py`); the only test
  that touches a real vector store uses a temporary Chroma directory.
- Never commit secrets, a populated `.env`, or personal contact details. The SEC contact in
  CI comes from a GitHub secret.
- Changes to evaluation thresholds should be justified with measured scores.
- Add a line to `CHANGELOG.md` for user-visible changes.

## Project layout

See the repository layout in the [README](README.md) and the design notes in
[docs/UPGRADE_PLAN.md](docs/UPGRADE_PLAN.md).
