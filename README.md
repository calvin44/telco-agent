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

## Fake telco backend

A separate FastAPI app with seeded CRM and billing data for 4 fictional customers, used to test
the agent. Each customer's latest bill went up for a different reason: data overage (C001),
roaming (C002), an expired promo (C003) and a new VAS subscription (C004).

```sh
uv run uvicorn fake_telco.app:app --port 8001 --reload
curl localhost:8001/crm/customers/C002
curl "localhost:8001/billing/customers/C002/bills?months=2"   # months: 1-6, default 2
```

The agent calls it through `telco_agent.telco_backend.TelcoBackendClient`
(base URL: `TELCO_BACKEND_BASE_URL`).

## Checks

Tests and lint:

```sh
uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest
```
