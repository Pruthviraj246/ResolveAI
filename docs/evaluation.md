# Offline evaluation

Run `python -m resolve.evaluate` in the project environment. It writes [JSON](../reports/offline.json) and [Markdown](../reports/offline.md) and returns a nonzero exit code for any failed scenario. API runs write under data/reports. Set up credentials before using `python -m resolve.evaluate --mode llm`. Keep those results separate.

## Observed Windows run

| Measure | Result | Definition |
|---|---:|---|
| Correct diagnosis | 12/12 | Expected cause fragment and action identifier |
| Relevant evidence | 12/12 | API and log references with the expected marker on the same request ID |
| Validation | 12/12 | Isolated replay passed status and order contract |
| Tool execution | 80/80 | Instrumented call returned without throwing, including expected error responses |
| Unsupported diagnosis | 0/13 | A hypothesis without the expected correlated references |
| Correct escalation | 1/1 | No diagnosis after two successful diagnostic passes on the healthy control |
| Mean latency | 75.91 ms | Wall time per investigation including graph construction, excluding process startup, storage and human review |
| Tokens | unavailable | Offline run made no model calls |

The control has false diagnosis and validation fields by design. Read success for its overall outcome. In LLM mode token totals depend on provider metadata. Labels reside in evaluate.py. The scorer compares outputs after execution. No scenario number or answer key enters the model context and the benchmark supplies no historical resolutions. The simulator knows which fault to inject. The offline investigator uses hand-authored runbook signals for the same fault family. This is a regression benchmark with a single negative example, no blind holdout and no basis for production extrapolation.

## Replay matrix

Select the numbered fixture in New investigation and start with its supplied ticket. Inspect the indicated evidence before reviewing the proposal. Every fault should return a valid 200 after a single correction. The [handbook](../runbooks/orders.md) explains each correction. The parametrized replay test checks all twelve.

| Case | Observation | Cause and corrective replay |
|---|---|---|
| 1 | 500, ZeroDivisionError | Zero quantity. Use one unit |
| 2 | 401, expired session | Renew session |
| 3 | 403, read denied | Restore reader scope |
| 4 | 404, lookup 404 | Correct receipt to order 42 |
| 5 | 429, Retry-After | Exhausted budget. Simulate renewed window |
| 6 | 503, unhealthy inventory | Restore inventory availability |
| 7 | Deadline, inventory wait | Remove 350 ms dependency delay |
| 8 | 400, decoder failure | Serialize complete JSON |
| 9 | 500, unconfigured | Supply missing ORDER_REGION fixture |
| 10 | 500, pool disconnected | Restore database connectivity flag |
| 11 | 500, SQL column error | Replace price with amount |
| 12 | 500, null customer join | Restore missing customer 7 |
| 13 | Healthy lookup twice | No supported cause. Escalate |

To investigate a regression, compare the failed row's action and analysis with the API trace. Check the status and correlated event first, then the retrieved source and sandbox response. In provider mode a missing key or schema failure must never count as a successful control.
