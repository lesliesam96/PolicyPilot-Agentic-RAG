.PHONY: install lint test ingest app eval

install:
	uv sync --extra dev --extra eval

lint:
	uv run ruff check .

test:
	uv run pytest -q

ingest:
	uv run python -m policypilot.ingestion.pipeline

app:
	uv run streamlit run src/policypilot/app/streamlit_app.py

eval:
	uv run python -m policypilot.eval.agent_eval
