"""Labels are only read by the scorer. Never import this module in the graph."""

import argparse
import asyncio
import time
from pathlib import Path
from statistics import mean

from pydantic import BaseModel

from .engine import Incident, Mode, investigate
from .lab import TICKETS

# Independent expected diagnosis fragments, log markers and correction IDs.
TRUTH = [
    ("zero units", "division by zero", "guard_divisor"),
    ("expired session", "session expired", "renew_session"),
    ("read scope", "orders.read denied", "grant_reader"),
    ("nonexistent order", "order not found", "correct_link"),
    ("request budget", "quota exhausted", "wait_window"),
    ("dependency is unavailable", "inventory offline", "restore_inventory"),
    ("exceeds the client deadline", "inventory wait", "reduce_delay"),
    ("truncated JSON", "JSON decode failed", "serialize_json"),
    ("no ORDER_REGION", "ORDER_REGION absent", "set_region"),
    ("lost its connection", "pool disconnected", "restore_pool"),
    ("price instead of amount", "no such column: price", "use_column"),
    ("missing customer", "customer join empty", "restore_customer"),
]


class Results(BaseModel):
    mode: Mode
    metrics: dict[str, float | int | None]
    rows: list[dict]


async def evaluate(mode: Mode = "offline") -> Results:
    rows = []
    calls = []
    for n, ticket in enumerate(TICKETS, 1):
        start = time.perf_counter()
        i = await investigate(Incident(ticket=ticket, case=n, mode=mode))
        ms = round((time.perf_counter() - start) * 1000, 2)
        calls.extend(c.ok for c in i.trace)
        h = i.hypothesis
        fault = n <= len(TRUTH)
        cause, signal, action = TRUTH[n - 1] if fault else ("", "", "")
        relevant = bool(
            h
            and "logs" in h.references
            and "api" in h.references
            and any(
                r["message"] == signal
                and r["request_id"] == i.evidence["api"]["request_id"]
                for r in i.evidence["logs"]["events"]
            )
        )
        correct = bool(h and fault and cause in h.cause and h.action == action)
        passed = i.validation.get("passed", False)
        escalated = (
            i.status == "escalated"
            and not h
            and all(c.ok for c in i.trace)
            and i.stages.count("api") == 2
        )
        success = correct and relevant and passed if fault else escalated
        rows.append(
            dict(
                case=n,
                status=i.status,
                action=h.action if h else None,
                correct=correct,
                relevant=relevant,
                validated=passed,
                unsupported=bool(h and not relevant),
                escalated=escalated,
                ms=ms,
                tokens=i.tokens,
                success=success,
                analysis=""
                if success
                else " ".join(i.missing)
                or f"Expected {action or 'abstention'} with matching evidence",
            )
        )
    metrics = {
        key: mean(int(r[key]) for r in rows[:-1])
        for key in ("correct", "relevant", "validated")
    }
    metrics.update(
        unsupported=mean(int(r["unsupported"]) for r in rows),
        escalation=float(rows[-1]["escalated"]),
        tools=mean(map(int, calls)),
        calls=len(calls),
        mean_ms=round(mean(r["ms"] for r in rows), 2),
        tokens=sum(r["tokens"] for r in rows)
        if all(r["tokens"] is not None for r in rows)
        else None,
    )
    return Results(mode=mode, metrics=metrics, rows=rows)


def export(result: Results, folder: Path):
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / result.mode
    lines = [
        f"# ResolveAI / {result.mode}",
        "",
        *[f"- {k} = {v}" for k, v in result.metrics.items()],
        "",
        "Case | Outcome | Action | Passed | ms | Notes",
        "---|---|---|---|---|---",
    ]
    for r in result.rows:
        lines.append(
            " | ".join(
                str(r[k])
                for k in ("case", "status", "action", "success", "ms", "analysis")
            )
        )
    path.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf8")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(result.model_dump_json(indent=2), encoding="utf8")
    tmp.replace(path.with_suffix(".json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["offline", "llm"], default="offline")
    result = asyncio.run(evaluate(parser.parse_args().mode))
    export(result, Path("reports"))
    print(result.metrics)
    raise SystemExit(int(not all(r["success"] for r in result.rows)))
