import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .engine import Incident


@contextmanager
def database():
    dsn = os.getenv("RESOLVE_POSTGRES")
    if dsn:
        import psycopg

        db = psycopg.connect(dsn, connect_timeout=4)
    else:
        path = Path(os.getenv("RESOLVE_DB", "data/cases.sqlite"))
        path.parent.mkdir(exist_ok=True, parents=True)
        db = sqlite3.connect(path)
    try:
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY, created BIGINT, status TEXT, body TEXT)"
            )
            yield lambda sql, args=(): db.execute(
                sql.replace("?", "%s") if dsn else sql, args
            )
    finally:
        db.close()


def save(i: Incident, previous: str | None = "running"):
    import time

    with database() as execute:
        if previous is None:
            execute(
                "INSERT INTO incidents VALUES(?,?,?,?)",
                (i.id, time.time_ns(), i.status, i.model_dump_json()),
            )
        elif not execute(
            "UPDATE incidents SET status=?, body=? WHERE id=? AND status=?",
            (i.status, i.model_dump_json(), i.id, previous),
        ).rowcount:
            raise ValueError("State has changed")


def get(key: str) -> Incident | None:
    with database() as execute:
        row = execute("SELECT body FROM incidents WHERE id=?", (key,)).fetchone()
        return Incident.model_validate_json(row[0]) if row else None


def recent(approved=False) -> list[Incident]:
    with database() as execute:
        condition = "WHERE status='approved'" if approved else ""
        return [
            Incident.model_validate_json(r[0])
            for r in execute(
                f"SELECT body FROM incidents {condition} ORDER BY created DESC LIMIT 100"
            )
        ]


def history() -> list[dict]:
    return [
        dict(
            source="incident/" + i.id,
            text=h.cause + " — " + h.proposal,
            status=i.evidence["api"]["status"],
        )
        for i in recent(True)
        if (h := i.hypothesis) and i.validation.get("passed")
    ]
