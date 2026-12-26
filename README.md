# ResolveAI
[![CI](https://github.com/Pruthviraj246/ResolveAI/actions/workflows/ci.yml/badge.svg)](https://github.com/Pruthviraj246/ResolveAI/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)](requirements.txt)
[![License MIT](https://img.shields.io/badge/License-MIT-168577)](LICENSE)

**ResolveAI investigates support tickets, reproduces failures and tests proposed fixes in an isolated order service.** It connects each diagnosis to a request trace and a cited runbook. Only a successful replay followed by human approval adds a resolution to searchable history.

[Two-minute demo](docs/demo-script.md) · [Architecture](docs/architecture.md) · [API and MCP](docs/api.md) · [Benchmark results](reports/offline.md)

## One ticket, two possible causes

> The latest release breaks order lookup with a server error.

Both cases below return HTTP 500. The evidence changes the recommended action.

| Investigation | Decisive evidence | Sandbox check |
| --- | --- | --- |
| **11 · Schema drift** | SQLite reports `no such column: price`. The orders table contains `amount`. | Change the query to use `amount` and verify the order total. |
| **12 · Missing customer** | A left join returns order 42 with a null customer ID. | Restore customer 7 in a fresh fixture and verify the order belongs to Ada. |
| **13 · Negative control** | The lookup succeeds twice. No failure signature matches. | Escalate for more information and withhold approval. |

The default demo runs offline with synthetic data. No API key or embedding model download is required. This independent educational project has no commercial affiliation.

## Quick start

```sh
git clone https://github.com/Pruthviraj246/ResolveAI.git
cd ResolveAI
```

With Docker Compose, run `docker compose up --build` and open [the dashboard](http://127.0.0.1:8501). To run directly with Python, follow the steps below.

### Windows and Python 3.12

Use 64-bit Python 3.12 for the pinned packages. In PowerShell from the repository root, use [uv](https://docs.astral.sh/uv/) to provision Python and the environment.

```powershell
uv venv --python 3.12 .runtime
uv pip install --python .runtime -r requirements.txt
.\.runtime\Scripts\python.exe -m uvicorn resolve.api:app --host 127.0.0.1 --port 8710
```

Start the dashboard in a second PowerShell window from the same folder.

```powershell
.\.runtime\Scripts\python.exe -m streamlit run dashboard.py --server.address 127.0.0.1
```

Open [Dashboard](http://127.0.0.1:8501) or [API explorer](http://127.0.0.1:8710/docs). Use **New investigation → Start investigation → Review resolution**. Approval records a decision locally. Stop the foreground servers with Ctrl+C.

With Python 3.12 already installed, the equivalent setup is `py -3.12 -m venv .runtime` followed by `.\.runtime\Scripts\python.exe -m pip install -r requirements.txt`. On Linux use `python3.12 -m venv .runtime` and `.runtime/bin/python` for subsequent commands.

## How it works

```mermaid
flowchart TD
  UI[Streamlit] --> API[FastAPI]
  API --> G[LangGraph planner]
  G --> D[HTTP, logs and read-only SQL]
  MCP[MCP stdio] --> D
  D --> S[Order service and SQLite]
  D --> H[Hypothesis verification]
  R[FAISS runbooks and approved history] --> H
  H -->|Missing evidence| Retry[Retry once or escalate]
  H -->|Corroborated| V[Isolated replay]
  V -->|Contract passes| A[Human review]
  V -->|Fails| E[Escalate]
  A -->|Approved| R
```

The graph checks request IDs, HTTP responses and log signatures before a replay. A passing replay must return HTTP 200, order 42, customer Ada and unit price 120. Reviewers can inspect the tool trace, export the report and approve or reject the proposal. No production changes are made.

## Run checks

```powershell
.\.runtime\Scripts\python.exe -m pytest -q
.\.runtime\Scripts\python.exe -m resolve.evaluate
```

With the API running, `.\.runtime\Scripts\python.exe scripts/check_dashboard.py` exercises six Streamlit views and creates an approved synthetic case.

### Connect an MCP client

Adapt [mcp.example.json](mcp.example.json) to your project directory. The server exposes seven tools for logs, service health, API inspection, schema inspection, restricted SQL, runbooks and approved incident history. Run `python -m resolve.mcp_server` from the active environment to start the stdio server. See [tool examples](docs/api.md#mcp).

## Modes and deployment

- **Offline** is the default. No credentials or model downloads. Deterministic rules match observed signals to retrieved runbooks. The selected fixture controls reproduction. Ticket text helps route diagnostics.
- **LLM** requires explicit selection. Copy `.env.example` to `.env`, set RESOLVE_PROVIDER to openai or anthropic, RESOLVE_MODEL to a structured-output model in your account, and its corresponding API key. Restart the API. Only synthetic technical evidence and retrieved records enter model selection. Charges may apply. To evaluate separately run `python -m resolve.evaluate --mode llm` inside the environment.
- **Storage** defaults to data/cases.sqlite. For optional PostgreSQL incident storage install `python -m pip install "psycopg[binary]>=3.2,<4"` in the environment and configure RESOLVE_POSTGRES with a DSN for a dedicated empty database. The service fixtures always use SQLite.
- **Docker** runs offline with `docker compose up --build`. Both host ports bind to loopback. The cases volume persists across `docker compose down`. Stop local servers before using the same ports.

## Observed offline checks

31 pytest cases passed on Windows with Python 3.12.15. The [saved run](reports/offline.md) found the expected cause and validated a correction in 12/12 injected failures, escalated 1/1 healthy controls and completed 80/80 instrumented calls. Mean investigation time was 75.91 ms. This is a small authored regression suite with matching runbooks. It cannot establish accuracy on novel incidents or LLM performance.

## Documentation and limitations

[Architecture](docs/architecture.md) · [Agent workflow](docs/agent-workflow.md) · [API and MCP](docs/api.md) · [Security](docs/security.md) · [Evaluation](docs/evaluation.md) · [Troubleshooting](docs/troubleshooting.md) · [Two-minute demo](docs/demo-script.md) · [Interview guide](docs/interview-guide.md)

Keep the service on loopback. The lab assumes a single trusted operator and lacks authentication and automatic crash recovery. Use synthetic tickets only. PostgreSQL and paid provider execution remain unverified. Next priorities are held-out ambiguous failures, recovery of interrupted investigations and authenticated reviewer identities.

MIT licensed. See [LICENSE](LICENSE).
