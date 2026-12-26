# Troubleshooting

| Symptom | Check |
|---|---|
| Dashboard shows an API error | Open http://127.0.0.1:8710/scenarios. Start the API from the repository root. Verify RESOLVE_API and restart Streamlit. |
| Address already in use | Reuse the running demo or stop the previous server before starting another copy. Docker shares the host ports. |
| FAISS DLL fails during pytest collection on Windows | Use the pinned 64-bit Python 3.12 environment and run pytest from the root. The supplied pyproject uses sys capture. Try python -m pytest -s if a runner overrides capture. |
| MCP client cannot import resolve | Check the absolute executable path, cwd and RESOLVE_DB in mcp.example.json. The server waits silently for stdio messages. |
| Model escalates | Inspect trace.detail. Check provider, model ID, provider key and structured output support. Retry in a new incident. Offline mode needs none of these. |
| Approval gives 409 | Refresh the record. Only a validated case still in review can transition. |
| Case remains running after crash | Inspect saved observations, restart the API and create a new case. Mid-node replay is unavailable. |
| Empty history | Only approved successful proposals appear. Check that API and MCP use the same database. |
| Search misses an article | Try literal log terms. Restart the API after changing the handbook. |
| No offline benchmark shown | Run the Evaluation page or regenerate reports with python -m resolve.evaluate. The API prefers data/reports over bundled results. |
