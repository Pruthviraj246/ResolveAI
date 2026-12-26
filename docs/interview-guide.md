# Interview guide

## Explain the investigation

Start with case 11. A failed deployment is a clue. A missing column exception and an actual schema listing supply stronger evidence. Replaying the same lookup after changing just the column tests the diagnosis. Contrast this with case 12 where the same status occurs, the schema is intact and the left join returns a null customer.

## Questions worth rehearsing

**Where is the AI?** LangGraph orchestrates specialized stages in both modes. Offline classification uses keywords and diagnosis uses rules. In provider mode LangChain asks a configured chat model to select a structured action from retrieved evidence. Code checks the result. No paid model benchmark was run. Describe the offline score as a regression result.

**Why a graph?** Branches encode when SQL is useful, when more evidence is needed and when execution must stop. A bounded graph gives repeatable failure paths. A simple function would be cheaper for a single linear playbook.

**Why separate hypothesis and validation?** Matching a known signature is observational evidence. The sandbox intervenes on one setting and measures the result. An unrelated patch leaves case 1 broken. Even a successful replay only covers the simulated request.

**How do you debug 401 versus 403?** Inspect the session signal first. An expired session needs renewal. A valid identity with missing scope needs an entitlement check. Granting extra access indiscriminately is unsafe.

**Why a left join?** An inner join drops the orphaned order. A left join retains order 42 and reveals the missing customer through a null right-hand ID. The query reads a disposable fixture under SQLite restrictions.

**What does RAG add?** Retrieval supplies cited diagnostic rules, operator guidance and reviewed history. Token hashing avoids model downloads but loses synonyms and can collide. Compare retrieval recall on paraphrased tickets before replacing it with a learned embedding.

**How does MCP fit?** A separate stdio server exposes the same local functions to clients using typed schemas. The graph avoids a subprocess round trip. Show the discovery and execution test in tests/test_system.py.

**Can a ticket approve itself?** Ticket words influence routing only. The model sees synthetic observations and can select an action identifier. Only a separate decision request can approve a validated result. The API assumes a trusted local operator and needs authentication before shared use.

**What happens on concurrent approval?** The database update checks the previous status. A competing decision loses with 409. A crashed investigation has a readable snapshot but no automatic resume.

**What would you improve first?** Add withheld cases with conflicting evidence, partial outages and similar symptoms. Measure false approvals and escalation precision, then add reviewer identity, background jobs and durable resume.

## Resume bullets

- Built a Python incident investigation platform with LangGraph, FastAPI, SQLite and Streamlit to correlate HTTP failures, request logs and SQL evidence across 12 simulated order-service faults.
- Implemented seven MCP diagnostic tools and FAISS runbook retrieval with source citations, restricted SQL and human approval for validated resolutions.
- Developed 31 passing pytest cases and a deterministic evaluation harness that identified and validated fixes for 12/12 known faults and escalated one non-reproducible control.
