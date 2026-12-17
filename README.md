# telco-agent

Multilingual (Bahasa Indonesia / English / Mandarin) customer-service agent for a fictional Indonesian telco, built with FastAPI and the OpenAI Python SDK.

## Quickstart

```sh
cp .env.example .env   # then set OPENAI_API_KEY
uv sync
uv run uvicorn telco_agent.main:app --reload
```

Try the message analyzer (calls the real OpenAI API):

```sh
uv run python scripts/try_analyze.py "Kenapa tagihan saya bulan ini naik?"
```

Tests and lint:

```sh
uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest
```
