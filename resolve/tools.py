import asyncio
import re
import sqlite3
import time
from collections import Counter
from datetime import datetime
from typing import Literal

import httpx
from pydantic import BaseModel

from .lab import Lab


def redact(value: str) -> str:
    value = re.sub(
        r"(?i)\b(?:bearer|basic)\s+\S+|sk-[\w-]+|eyJ[\w.-]+", "[hidden]", value
    )
    return re.sub(
        r"""(?i)(?:password|passwd|secret|token|api[_-]?key|authorization|cookie)["']?\s*[:=]\s*(?:"[^"]*"|'[^']*'|[^\s,;]+)""",
        "[hidden]",
        value,
    )


def search_logs(
    events: list[dict],
    severity: Literal["INFO", "WARN", "ERROR"] | None = None,
    request_id: str | None = None,
    since: datetime | None = None,
) -> dict:
    rows = [
        {k: redact(v) for k, v in r.items()}
        for r in events
        if (not severity or severity == r["level"])
        and (not request_id or request_id == r["request_id"])
        and (
            not since
            or datetime.fromisoformat(r["time"]).timestamp() >= since.timestamp()
        )
    ]
    return {
        "events": rows,
        "patterns": dict(Counter(r["message"] for r in rows if r["level"] != "INFO")),
        "requests": dict(Counter(r["request_id"] for r in rows)),
    }


class Order(BaseModel):
    id: int
    customer: str
    unit_price: float


async def probe(lab: Lab, health: bool = False) -> dict:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=lab.app),
        base_url="http://lab",
        trust_env=False,
    ) as client:
        if health:
            return (await client.get("/health")).json()
        c = lab.cfg
        start = time.perf_counter()
        try:
            async with asyncio.timeout(0.12):
                r = await client.post(
                    f"/orders/{c['order']}",
                    headers={
                        "Authorization": "Bearer " + c["session"],
                        "Content-Type": "application/json",
                    },
                    content=c["payload"],
                )
            try:
                order = Order.model_validate_json(r.content, strict=True)
                valid = (
                    order.id == 42
                    and order.unit_price == 120
                    and order.customer == "Ada"
                )
            except ValueError:
                valid = False
            result = dict(
                status=r.status_code,
                valid=valid,
                retry_after=r.headers.get("retry-after"),
            )
        except TimeoutError:
            result = dict(status=0, valid=False, error="timeout")
        return {
            **result,
            "ms": round((time.perf_counter() - start) * 1000, 2),
            "request_id": lab.logs[-1]["request_id"] if lab.logs else None,
        }


def schema(lab: Lab) -> dict:
    if not lab.cfg["connected"]:
        return {"error": "disconnected"}
    return {
        t: [r[1] for r in lab.db.execute(f"PRAGMA table_info({t})")]
        for t in ("customers", "orders")
    }


def query(lab: Lab, sql: str) -> dict:
    """Only reads of fixture tables. Deny functions except small aggregates."""
    if (
        len(sql) > 500
        or not re.match(r"(?i)^\s*select\b", sql)
        or ";" in sql
        or "\x00" in sql
    ):
        raise ValueError("One short SELECT required")
    if not lab.cfg["connected"]:
        return {"error": "disconnected"}

    def authorize(op, a, b, *_):
        allowed = (
            op == sqlite3.SQLITE_SELECT
            or (op == sqlite3.SQLITE_READ and a in ("customers", "orders"))
            or (op == sqlite3.SQLITE_FUNCTION and b in ("count", "min", "max", "sum"))
        )
        return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY

    db = lab.db
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 8192)
    db.set_authorizer(authorize)
    db.set_progress_handler(lambda: 1, 20000)
    try:
        cur = db.execute(sql)
        return {
            "columns": [c[0] for c in cur.description],
            "rows": [list(row) for row in cur.fetchmany(50)],
        }
    except sqlite3.Error as e:
        raise ValueError("Query rejected") from e
    finally:
        db.set_authorizer(None)
        db.set_progress_handler(None, 0)
