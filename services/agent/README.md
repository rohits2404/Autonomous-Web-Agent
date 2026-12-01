# Agent service (FastAPI)

Python API for browser automation, LangGraph agent, async tasks, SSE, SQLite history, and runtime settings.

For full install, env, and allowlist documentation see the [repository README](../../README.md).

## Setup

**Do not run `pip install` on Homebrew/system Python** (macOS PEP 668). Always use the project virtualenv:

```bash
cd services/agent
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
# prompt should show (.venv) — NOT only (base)
pip install -e .
playwright install chromium
cp ../../.env.example .env   # add GROQ_API_KEY
```

Or use the helper script (same steps):

```bash
cd services/agent
bash scripts/setup.sh
source .venv/bin/activate
```

### Troubleshooting: `externally-managed-environment`

You ran `pip install` **without** activating `.venv`, or Conda `(base)` is still active.

1. `conda deactivate` (repeat until `(base)` is gone, if you use Conda).
2. `cd services/agent && source .venv/bin/activate`
3. Confirm: `which pip` → must end with `services/agent/.venv/bin/pip`
4. `pip install -e .`

## Run

**With venv activated:**

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Verify

- Health: [http://localhost:8000/health](http://localhost:8000/health)
- OpenAPI: [http://localhost:8000/docs](http://localhost:8000/docs)
- Smoke navigate (allowlisted URL):
  ```bash
  curl -s -X POST http://localhost:8000/debug/navigate \
    -H "Content-Type: application/json" \
    -d '{"url":"https://en.wikipedia.org/wiki/Python"}'
  ```
- Page snapshot (observe):
  ```bash
  curl -s "http://localhost:8000/debug/snapshot?url=https://en.wikipedia.org/wiki/Python&persist=true" \
    | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['element_count']); print(d['screenshot_path'])"
  ```
- Async task:
  ```bash
  curl -s -X POST http://localhost:8000/tasks -H "Content-Type: application/json" \
    -d '{"prompt":"Go to Python programming language on Wikipedia","start_url":"https://en.wikipedia.org/wiki/Python","max_steps":7}'
  # Then: curl -s http://localhost:8000/tasks/<task_id> | python3 -m json.tool
  ```
- Blocking run-sync loop:
  ```bash
  curl -s -X POST http://localhost:8000/tasks/run-sync \
    -H "Content-Type: application/json" \
    -d '{"prompt":"Go to Python programming language on Wikipedia","start_url":"https://en.wikipedia.org/wiki/Python","max_steps":7}' \
    | python3 -m json.tool
  ```
- One LLM step (requires `GROQ_API_KEY`):
  ```bash
  curl -s -X POST http://localhost:8000/debug/one-step \
    -H "Content-Type: application/json" \
    -d '{"prompt":"Search for Python on Wikipedia","url":"https://en.wikipedia.org/wiki/Python","execute":false}' \
    | python3 -m json.tool
  ```