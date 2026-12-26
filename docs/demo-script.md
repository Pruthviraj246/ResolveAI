# Two-minute walkthrough

**0:00–0:15 · Overview**

“Several order failures return the same HTTP 500. I built ResolveAI to show what evidence distinguishes them and how to check a proposed correction before a person accepts it.”

**0:15–0:35 · New investigation**

Choose fixture 11, leave offline selected and start. “The fixture controls a disposable order service. This run uses deterministic diagnosis, so I can reproduce it without an API key. The ticket suggests a regression but doesn’t identify the failing query.”

**0:35–1:05 · Workspace**

Open API, logs and schema. “The request ID connects the failure to a SQLite exception. The query asks for price. The orders table contains amount. The customer join succeeds, so a missing customer doesn’t explain this failure.” Open sources and point to Schema drift.

**1:05–1:30 · Resolution**

“The proposed correction changes one column reference in a fresh service instance. The replay checks status, order ID, customer and price. I can reject it or approve it for local reuse.” Approve, export JSON and search for column in Knowledge base.

**1:30–1:48 · Negative control**

Start fixture 13. “This time the service responds normally. The graph retries with database evidence and escalates. There’s no correction to approve.”

**1:48–2:00 · Evaluation**

“Here are the twelve known faults and one healthy control. The saved offline run passed all thirteen. My next experiment would use unseen and ambiguous failures to measure generalization.”
