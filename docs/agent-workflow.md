# Investigation lifecycle

```mermaid
flowchart TD
  Intake --> Classify --> Plan --> API --> Logs
  Logs -->|storage, 500 or retry| Database --> Health
  Logs -->|otherwise| Health
  Health --> Retrieve --> Hypothesis --> Verify
  Verify -->|insufficient, once| API
  Verify -->|still unsupported| Escalate
  Verify -->|corroborated| Propose --> Sandbox
  Sandbox -->|failure| Escalate
  Sandbox -->|contract passes| Review
  Review -->|human accepts| Report --> History
  Review -->|human rejects| RejectedReport
  Escalate --> UnverifiedReport
```

1. Intake validates the fixture and redacts the ticket. The planner categorizes keywords and may request SQL early. HTTP 500 and retries independently trigger SQL.
2. Match the status, a retrieved citation and an event from the same request. Additional gates include a missing customer in a left join, degraded health, a Retry-After header or schema evidence. LLM mode must also select the matching action. The model cannot supply executable code or invent report prose.
3. Recheck support before proposing the curated action. Confidence is categorical. A second pass expands evidence. The tool budget is 14 and the graph recursion limit is 30. Async diagnostics have a two-second outer deadline and model inference has a 20-second deadline. Synchronous local operations rely on bounded inputs and SQLite instruction limits.
4. Replay on an isolated clone with one override. A 200 alone is insufficient. Require order 42, customer Ada and unit price 120. This verifies the fixture correction only.
5. The graph ends at review or escalation. The API saves stage snapshots and a draft. A separate decision request completes the report and controls history eligibility. Duplicate transitions return 409. Review survives restarts. A process crash during execution can leave a running snapshot requiring a new investigation.
