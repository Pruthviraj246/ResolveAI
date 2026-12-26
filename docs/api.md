# Local API and MCP

Use [interactive OpenAPI](http://127.0.0.1:8710/docs). All responses are JSON.

| Method and path | Result |
|---|---|
| GET /scenarios | Ordered tickets, numbered from one |
| POST /incidents | 201 with case, ticket, mode and generated id |
| GET /incidents | Latest 100 records |
| GET /incidents/{id} | Current snapshot and report |
| POST /incidents/{id}/execute | Wait for review or escalation |
| GET /incidents/{id}/evidence | Observations keyed by instrument |
| GET /incidents/{id}/trace | Tool names, durations and failures |
| POST /incidents/{id}/decision | Boolean approve, false rejects |
| GET /knowledge?q=inventory | Ranked sections and citations |
| GET /history | Latest 100 approved resolutions |
| POST /evaluations?mode=offline | Execute and save a benchmark |
| GET /evaluations?mode=offline | Latest API run or bundled report |

Invalid inputs return 422, unknown records 404 and conflicting transitions 409. Use llm instead of offline only after configuring the provider.

```powershell
$base = 'http://127.0.0.1:8710'
$i = Invoke-RestMethod "$base/incidents" -Method Post -ContentType application/json -Body '{"case":11,"ticket":"Order lookup fails after update"}'
$url = "$base/incidents/$($i.id)"
Invoke-RestMethod "$url/execute" -Method Post
Invoke-RestMethod "$url/evidence"
Invoke-RestMethod "$url/trace"
Invoke-RestMethod "$url/decision" -Method Post -ContentType application/json -Body '{"approve":true}'
Invoke-RestMethod "$base/knowledge?q=column"
Invoke-RestMethod "$url" | ConvertTo-Json -Depth 20 | Set-Content incident.json
```

## MCP

Adapt [the client entry](../mcp.example.json) to your interpreter and project directory. On Windows use the absolute path to `.runtime/Scripts/python.exe`. Launch from the repository root if the client ignores cwd. The seven stdio tools share implementations with the graph. The graph uses local calls directly. Try these argument objects in a client.

| Tool | Example |
|---|---|
| inspect_api_response | `{"case":11}` |
| search_logs | `{"case":11,"severity":"ERROR"}` |
| get_service_health | `{"case":6}` |
| inspect_database_schema | `{"case":11}` |
| run_readonly_query | `{"case":12,"sql":"SELECT * FROM customers"}` |
| retrieve_runbook | `{"query":"quota exhausted"}` |
| get_incident_history | `{}` |

Use request_id from a probe in search_logs within the same session. Optional since uses ISO 8601. The most recent 100 events per fixture are retained. To reproduce the protocol test run `python -m pytest -q -k stdio`. It starts a real subprocess, initializes the session, checks discovery, calls every tool and tries invalid inputs.
