from collections import defaultdict, deque
from contextlib import contextmanager
from datetime import datetime
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from . import store, tools
from .knowledge import retrieve
from .lab import Lab

server = FastMCP("ResolveAI")
events = defaultdict(lambda: deque(maxlen=100))
Case = Annotated[int, Field(ge=1, le=13, strict=True)]


@contextmanager
def fixture(case: int):
    lab = Lab(case)
    try:
        yield lab
    finally:
        lab.db.close()


@server.tool()
async def search_logs(
    case: Case,
    severity: Literal["INFO", "WARN", "ERROR"] | None = None,
    request_id: str | None = None,
    since: datetime | None = None,
) -> dict:
    """Filter the last 100 events in this session. Probe once if none exist."""
    if not events[case]:
        await inspect_api_response(case)
    return tools.search_logs(list(events[case]), severity, request_id, since)


@server.tool()
async def get_service_health(case: Case) -> dict:
    """Check simulated database, region and inventory health."""
    with fixture(case) as lab:
        return await tools.probe(lab, True)


@server.tool()
async def inspect_api_response(case: Case) -> dict:
    """Time the local order request and check its response contract."""
    with fixture(case) as lab:
        response = await tools.probe(lab)
        events[case].extend(lab.logs)
        return response


@server.tool()
def inspect_database_schema(case: Case) -> dict:
    """List fixture columns for orders and customers."""
    with fixture(case) as lab:
        return tools.schema(lab)


@server.tool()
def run_readonly_query(
    case: Case, sql: Annotated[str, Field(min_length=1, max_length=500)]
) -> dict:
    """Execute a single restricted SELECT on the disposable order fixture."""
    with fixture(case) as lab:
        return tools.query(lab, sql)


@server.tool()
def retrieve_runbook(
    query: Annotated[str, Field(min_length=1, max_length=200)],
) -> dict:
    """Search local order runbooks with source references."""
    return {"matches": retrieve.invoke({"query": tools.redact(query), "history": []})}


@server.tool()
def get_incident_history() -> dict:
    """Read approved and validated resolutions without raw tickets."""
    return {"resolutions": store.history()}


if __name__ == "__main__":
    server.run(transport="stdio")
