# telco-agent

Multilingual customer-service agent (Bahasa Indonesia, English, Mandarin) for a **fictional** Indonesian telco. FastAPI + OpenAI Python SDK. Never use real telco names or branding.

## Commands
- Install: `uv sync`
- Test: `uv run pytest`
- Lint: `uv run ruff check .` (`--fix` to auto-fix)
- Format: `uv run ruff format .`
- Type check: `uv run pyright`
- Run: `uv run uvicorn telco_agent.main:app --reload`
- Run fake backend: `uv run uvicorn fake_telco.app:app --port 8001 --reload`

## Conventions
- Source in `src/telco_agent/`, tests in `tests/`.
- `fake_telco` (`src/fake_telco/`) is a test double; the agent reaches it only through `telco_agent.telco_backend` over HTTP and never imports it.
- Agent tools must never let the model supply customer_id or any other identity value. It always comes from the verified session in code.
- Dependencies only via `uv add` / `uv remove` (never pip); commit `uv.lock`.
- All config goes through `telco_agent.config.Settings` / `get_settings()`. Don't read `os.environ` directly. Never hard-code or commit secrets; `.env` is gitignored, `.env.example` documents every variable.
- Provider-specific settings are prefixed (`openai_*`) so another provider can be added alongside.
- Type hints on public functions.
- Tests must never call the real OpenAI API: mock the client or inject a fake.

## Definition of done
Before saying any task is complete, run:

```
uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest
```

and report the result.
