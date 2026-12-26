# Architecture

Parcel is a FastAPI service instantiated per investigation. HTTPX sends ASGI requests through routing, request parsing, handlers and serialization without opening an outbound socket. The 120 ms deadline wraps a cooperative async request. A timeout cancels the delayed handler. This cannot measure DNS, TLS or real network latency.

| Module | Responsibility |
|---|---|
| lab.py | Seed orders and customers, inject one setting, emit correlated events |
| tools.py | Check the response contract, filter logs, inspect schema and bound SQL |
| knowledge.py | Split Markdown at level-two headings and index normalized 2,048-dimensional hashed word vectors in FAISS |
| engine.py | Manage typed incident state, direct graph execution and constrain model choices |
| store.py | Persist serialized incidents and enforce expected state on updates |
| api.py | Expose Pydantic requests, human decisions and evaluation runs |
| mcp_server.py | Expose the diagnostic functions through an independent stdio interface |
| evaluate.py | Score completed runs against separate labels |

## Retrieval

Each [section](../runbooks/orders.md) has a source heading, a structured diagnostic rule and a remediation paragraph. Ingestion happens on import. A LangChain tool filters by status then ranks inner products. Exact log markers and request IDs guard against lexical collisions. Operator search returns at most five matches. Graph retrieval includes up to two recent matching approved resolutions. The index is rebuilt per search to keep the small collection fresh. This lexical representation misses paraphrases.

## Runtime boundaries

The simulator and sandbox use distinct in-memory databases. The graph never receives a database handle from a user or model. A decision transaction makes approved, validated rows visible to future searches without copying tickets into documentation. SQLite is the default persistence layer. A PostgreSQL connection can replace only that layer.

## Implementation references

[LangGraph graph API](https://docs.langchain.com/oss/python/langgraph/graph-api) · [LangChain models](https://docs.langchain.com/oss/python/langchain/models) · [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/) · [HTTPX transports](https://www.python-httpx.org/advanced/transports/) · [FAISS](https://github.com/facebookresearch/faiss/wiki/Getting-started) · [MCP Python SDK v1](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x) · [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) · [Streamlit AppTest](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest)
