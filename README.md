<div align="center">

<img src="./assets/onegate-banner.jpg" alt="OneGate — FastAPI and LiteLLM multi-provider gateway banner" width="100%" />

# OneGate

**One API for Groq, Gemini, and OpenAI — with authentication, rate limiting, response caching, automatic fallbacks, and SQLite cost tracking.**

<p>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.14+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.14+" /></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-0.168+-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" /></a>
  <a href="https://github.com/BerriAI/litellm"><img src="https://img.shields.io/badge/LiteLLM-1.115+-6366F1?style=flat-square" alt="LiteLLM" /></a>
  <a href="https://www.sqlite.org/"><img src="https://img.shields.io/badge/Storage-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite" /></a>
  <a href="https://docs.litellm.ai/"><img src="https://img.shields.io/badge/Docs-LiteLLM-0F172A?style=flat-square" alt="LiteLLM Docs" /></a>
</p>

<p>
  <a href="https://groq.com/"><img src="https://img.shields.io/badge/Primary-Groq-F55036?style=flat-square&logo=groq&logoColor=white" alt="Groq" /></a>
  <a href="https://ai.google.dev/"><img src="https://img.shields.io/badge/Fallback-Gemini-1A73E8?style=flat-square&logo=google&logoColor=white" alt="Gemini" /></a>
  <a href="https://openai.com/"><img src="https://img.shields.io/badge/Last_Resort-OpenAI-412991?style=flat-square&logo=openai&logoColor=white" alt="OpenAI" /></a>
  <a href="https://github.com/BerriAI/litellm"><img src="https://img.shields.io/github/stars/BerriAI/litellm?style=flat-square&label=BerriAI%2Flitellm&logo=github" alt="BerriAI/litellm stars" /></a>
</p>

<p>
  <a href="#architecture">Architecture</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#api-reference">API Reference</a> ·
  <a href="#testing">Testing</a> ·
  <a href="#litellm-sdk-vs-proxy">LiteLLM Reference</a> ·
  <a href="#security--guardrails">Security</a> ·
  <a href="#repository-tags">Tags</a>
</p>

</div>

---

## Why OneGate?

Without a gateway, every client app stores provider keys, repeats retry/fallback logic, and guesses at token spend. **OneGate** sits between your backends and LLM providers so you manage routing, auth, caching, and cost logging in one small FastAPI service:

- **Unified `POST /chat` endpoint** — clients send a message and a gateway key (`x-api-key`), never raw Groq, Gemini, or OpenAI credentials.
- **Automatic multi-provider fallback** — routes `chat` (`Groq`) → `chat-backup` (`Gemini`) → `chat-last` (`OpenAI`) via [`litellm.Router`](https://docs.litellm.ai/docs/routing).
- **Per-app auth & rate limiting** — constant-time key comparison (`secrets.compare_digest`) and a rolling `30 req / 60s` window per app (`401` / `429`).
- **App-isolated response cache** — SHA-256 keyed in-memory cache (`300s` TTL) scoped by `app_name` so clients never see each other's cached responses.
- **SQLite usage & cost tracking** — records timestamp, app, resolved model, input/output tokens, estimated cost (`completion_cost`), and latency in `usage.db` without storing prompt text.
- **Prompt & PII guard helper (`app/guard.py`)** — blocks prompt-injection phrases and redacts `EMAIL`, `CARD`, `AADHAAR`, `PHONE`, and `PAN` patterns *(implemented and tested; ready to wire into `app/main.py`)*.

---

## Architecture

<p align="center">
  <img src="./assets/onegate-architecture.jpg" alt="OneGate request flow architecture diagram" width="100%" />
</p>

### Request lifecycle

1. **Authenticate & rate limit** ([`app/auth.py`](./app/auth.py)) — matches `x-api-key` against `API_KEYS` (`app_name:secret`) and enforces 30 requests per 60 seconds per app.
2. **Cache lookup** ([`app/cache.py`](./app/cache.py)) — hashes `[app_name, payload]` with SHA-256; cache hits return immediately with `"cached": true`.
3. **Router completion** ([`app/config.py`](./app/config.py)) — calls `router.acompletion(model="chat", ...)`; if the primary provider fails, LiteLLM falls back to `chat-backup` (`Gemini`) and then `chat-last` (`OpenAI`). If all providers fail, returns `502 All providers failed`.
4. **Usage logging** ([`app/usage.py`](./app/usage.py)) — persists token counts, estimated cost, model name, and latency (`ms`) to `usage.db`.
5. **Cache write & response** ([`app/main.py`](./app/main.py)) — stores `{answer, model}` for 300s and returns `{answer, model, cached: false}`.

### Project structure

```text
OneGate/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app and POST /chat endpoint
│   ├── config.py        # dotenv loading + LiteLLM Router & fallback chain
│   ├── auth.py          # API_KEYS verification + 30 req/min sliding window
│   ├── cache.py         # App-scoped SHA-256 in-memory cache (TTL: 300s)
│   ├── usage.py         # SQLite usage & cost logger (usage.db)
│   └── guard.py         # Prompt-injection & PII redaction helper (not yet wired)
├── assets/
│   ├── onegate-banner.jpg
│   └── onegate-architecture.jpg
├── tests/
│   └── test_gateway.py  # FastAPI TestClient auth check
├── .env                 # Local secrets & model aliases (gitignored — never commit)
├── .gitignore
└── requirements.txt
```

---

## Quick Start

### Prerequisites

- **Python 3.14+** (tested on `3.14.4`)
- API keys for your upstream providers (Groq, Gemini, and/or OpenAI)

> **Supply-chain note:** LiteLLM versions `1.82.7` and `1.82.8` were affected by a March 2026 supply-chain incident. Use a current release (this repo is verified with `litellm 1.115.1`) and pin exact versions with `pip freeze` for repeatable installs.

### 1. Create a virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Installed runtime versions verified in this workspace:

| Package | Version | Role |
| :--- | :--- | :--- |
| `fastapi` | `0.168.4` | HTTP API framework & request validation |
| `uvicorn` | `0.58.0` | ASGI server |
| `litellm` | `1.115.1` | Unified provider calls, `Router`, and `completion_cost` |
| `python-dotenv` | `1.2.4` | Loads `.env` into `os.environ` |
| `pydantic` | `2.14.4` | `ChatIn` schema validation (`1–8000` chars) |
| `pytest` / `httpx` | `9.2.0` / `0.29.0` | Automated API testing |

### 2. Configure `.env`

Create a `.env` file in the project root (already listed in [`.gitignore`](./.gitignore)). Never commit `.env` or paste real keys into issues/chat.

```dotenv
# Upstream provider keys (read server-side by LiteLLM — never sent by clients)
GEMINI_API_KEY=<your-gemini-api-key>
GROQ_API_KEY=<your-groq-api-key>
OPENAI_API_KEY=<your-openai-api-key>

# Model aliases mapped in app/config.py
GEMINI_MODEL=gemini/gemini-3.5-flash-lite
GROQ_MODEL=groq/openai/gpt-oss-20b
OPENAI_MODEL=openai/gpt-6-luna

# Gateway client keys (comma-separated app_name:secret pairs that YOU invent)
API_KEYS=dev:replace-with-a-long-random-secret
```

Generate a strong gateway secret in one command:

```bash
python3 -c "import secrets; print('dev:' + secrets.token_urlsafe(24))"
```

> **`API_KEYS` vs. provider keys:** `x-api-key` in client requests matches the secret after `dev:` in `API_KEYS`—**not** `GROQ_API_KEY`, `GEMINI_API_KEY`, or `OPENAI_API_KEY`. Multiple apps can share the gateway using `API_KEYS=dev:<secret1>,mobile:<secret2>`.

### 3. Run the server

```bash
# Terminal 1 — use the venv binary directly (avoids picking up a global uvicorn)
.venv/bin/uvicorn app.main:app --reload
```

Interactive OpenAPI docs are available automatically at `http://localhost:8000/docs`.

> **Tip:** `uvicorn --reload` watches Python files, not `.env`. Restart the server after editing `.env`.

### 4. Send a request

```bash
# Terminal 2 — reads the first gateway key from .env without printing it
KEY=$(.venv/bin/python -c 'from dotenv import dotenv_values; print(dotenv_values(".env")["API_KEYS"].split(",")[0].split(":", 1)[1])')

curl -X POST http://localhost:8000/chat \
  -H "x-api-key: $KEY" \
  -H "Content-Type: application/json" \
  -d '{"message":"hello"}'
```

---

## API Reference

### `POST /chat`

#### Headers

| Header | Required | Description |
| :--- | :---: | :--- |
| `x-api-key` | Yes | Client secret matching an entry in `API_KEYS` (`app_name:secret`). |
| `Content-Type` | Yes | `application/json` |

#### Request Body

```json
{
  "message": "Explain fallback routing in one sentence."
}
```

Validated by `ChatIn` in [`app/main.py`](./app/main.py): `message` must be a string between `1` and `8000` characters.

#### Success Response (`200 OK`)

```json
{
  "answer": "Fallback routing sends a request to a backup model when the primary provider fails.",
  "model": "groq/openai/gpt-oss-20b",
  "cached": false
}
```

Sending the same request again from the same `app_name` within 300 seconds returns `"cached": true`.

#### Error Responses

| Status | Detail | Cause |
| :---: | :--- | :--- |
| `401` | `Invalid API Key` | Missing or unrecognized `x-api-key` header. |
| `422` | FastAPI validation error | Empty message or message longer than `8000` characters. |
| `429` | `Rate limit exceeded` | App exceeded `30` requests within the last `60` seconds. |
| `502` | `All providers failed` | Primary and all fallback models failed in `router.acompletion()`. |

---

## Model Routing & Fallback Chain

Defined in [`app/config.py`](./app/config.py):

| Alias | Env Var | Default Model | Role |
| :--- | :--- | :--- | :--- |
| `chat` | `GROQ_MODEL` | `groq/openai/gpt-oss-20b` | Primary |
| `chat-backup` | `GEMINI_MODEL` | `gemini/gemini-3.5-flash-lite` | First fallback |
| `chat-last` | `OPENAI_MODEL` | `openai/gpt-6-luna` | Last-resort fallback |

```python
fallbacks=[{"chat": ["chat-backup", "chat-last"]}]
```

> **Test a fallback:** Temporarily set `GROQ_MODEL` to a nonexistent model name, restart the server, and send a `POST /chat` request. The returned `model` field should switch to Gemini. Restore `GROQ_MODEL` afterward.

*Model catalogs change frequently (for example, Groq removed older Llama models from free/developer tiers and `gemini/gemini-1.5-flash` is retired). Check each provider's current model list if you hit a model-not-found error.*

---

## Usage Tracking (`usage.db`)

Every uncached provider call inserts a row into `usage.db` via [`app/usage.py`](./app/usage.py):

| Column | Description |
| :--- | :--- |
| `ts` | UTC timestamp (`CURRENT_TIMESTAMP`) |
| `app` | Authenticated `app_name` from `API_KEYS` |
| `model` | Resolved model returned by LiteLLM (`res.model`) |
| `tokens_in` / `tokens_out` | Prompt & completion token counts |
| `cost` | Estimated USD cost via `litellm.completion_cost()` (`NULL` if unknown) |
| `ms` | Upstream call latency in milliseconds |

Inspect recent logs:

```bash
.venv/bin/python -c '
import sqlite3
for row in sqlite3.connect("usage.db").execute("SELECT * FROM usage ORDER BY ts DESC LIMIT 10"):
    print(row)
'
```

Prompt and response text are intentionally **not** logged to avoid persisting sensitive data.

---

## Testing

Run the test suite with `python -m pytest` so the repository root is on `sys.path`:

```bash
.venv/bin/python -m pytest -v
```

Currently verifies:
- `tests/test_gateway.py::test_rejects_bad_key` — rejects invalid `x-api-key` headers with `401`.

---

## LiteLLM SDK vs. Proxy

OneGate uses the **LiteLLM Python SDK (`Router`)** rather than the standalone LiteLLM Proxy server. This overview aligns with [`BerriAI/litellm`](https://github.com/BerriAI/litellm) and [`docs.litellm.ai`](https://docs.litellm.ai/):

| Aspect | OneGate (FastAPI + LiteLLM SDK) | LiteLLM Proxy (self-hosted gateway) |
| :--- | :--- | :--- |
| **Best for** | Learning, custom middleware, lightweight services | Multi-team production gateways & virtual keys |
| **Routing & fallbacks** | Configured in Python (`app/config.py`) | `config.yaml`, Fallback Management API, Terraform |
| **Auth & budgets** | Env-based `API_KEYS` + in-memory 30/min limiter | DB-backed virtual keys, teams, budgets, Admin UI |
| **Container images** | Custom Dockerfile (single FastAPI process) | Official component images (`-stable` tags on GHCR) |
| **Scaling** | In-memory cache/rate limit (move to Redis + Postgres for >1 instance) | Reference stacks for ECS/Cloud Run + Redis + Postgres |

**Useful LiteLLM references**
- Repository: [github.com/BerriAI/litellm](https://github.com/BerriAI/litellm) (badges, deploy templates, and Docker `-stable` tags)
- Documentation: [docs.litellm.ai](https://docs.litellm.ai/) (Router, retries, cooldowns, and fallback chains)

---

## Security & Guardrails

- **Do not commit `.env`:** [`.gitignore`](./.gitignore) excludes `.env`, `.venv/`, `__pycache__/`, `*.py[cod]`, `usage.db`, and `.pytest_cache/`. If a key is ever exposed, revoke and rotate it immediately in the provider console.
- **Keep keys server-side:** Browser and mobile apps should call your backend, never OneGate with a shared master key or raw provider keys.
- **Wire `guard.py` before going live:** [`app/guard.py`](./app/guard.py) implements `guard(text: str) -> str` to reject prompt-injection phrases (`400 Request blocked`) and redact `EMAIL`, `CARD`, `AADHAAR`, `PHONE`, and `PAN` values before calling a model. It is **not yet called** in [`app/main.py`](./app/main.py). To enable it:

  ```python
  from .guard import guard

  # inside chat():
  clean = guard(body.message)
  # pass clean into both cache.make_key(...) and router.acompletion(messages=[...])
  ```

- **Production limitations of the current prototype:**
  - In-memory cache (`app/cache.py`) has no max size limit and resets on restart.
  - In-memory rate-limit counters (`app/auth.py`) reset on restart and are not shared across workers—move to Redis for multi-instance deployments.
  - Set `num_retries` and `timeout` on `Router(...)`, put HTTPS in front of Uvicorn, and configure spending caps in each provider's console before exposing publicly.

---

## Troubleshooting

| Symptom | Cause & Fix |
| :--- | :--- |
| `ModuleNotFoundError: No module named 'uvicorn'` pointing to `~/.local/bin/uvicorn` | Shell resolved a global wrapper instead of `.venv`. Run `.venv/bin/uvicorn app.main:app --reload` (or run `rehash` in zsh / `hash -r` in bash). |
| `curl: (7) Failed to connect to localhost port 8000` | Server isn't running yet or failed to start. Keep `uvicorn` running in Terminal 1 and run `curl` in Terminal 2. |
| `{"detail":"Invalid API Key"}` | You sent a provider key (e.g. `gsk_...`) or env var name instead of the secret after `dev:` on the `API_KEYS=` line in `.env`. |
| `ModuleNotFoundError: No module named 'app'` when running `pytest` | Run `.venv/bin/python -m pytest -v` instead of bare `pytest`. |
| Changes to `.env` don't take effect | `--reload` ignores `.env`; stop and restart `uvicorn`. |

---

## Roadmap

- [ ] Wire `app/guard.py` into `POST /chat` (before cache lookup & router call)
- [ ] Add `num_retries`, `timeout`, and optional streaming (`stream=True`)
- [ ] Add `/health` and `/usage` summary endpoints
- [ ] Replace in-memory cache/rate limiter with Redis and SQLite with Postgres for multi-worker deployments
- [ ] Add Dockerfile and mock-provider tests covering fallback chains, caching, and rate limits

---

## Repository Tags

Suggested GitHub topics for discovery (matching the LiteLLM & FastAPI ecosystem):

`llm-gateway` `litellm` `fastapi` `python` `openai` `gemini` `groq` `multi-provider` `fallback-routing` `rate-limiting` `response-caching` `cost-tracking` `sqlite` `guardrails` `ai-infrastructure`
