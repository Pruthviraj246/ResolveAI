import asyncio
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StrictBool

from . import store
from .engine import Call, Incident, Intake, Mode, decide, investigate
from .evaluate import Results, evaluate, export
from .knowledge import retrieve
from .lab import TICKETS
from .tools import redact

app = FastAPI(title="ResolveAI", version="1.0")
lock = asyncio.Lock()


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    return JSONResponse({"detail": "Invalid input. Check the OpenAPI schema."}, 422)


@app.get("/scenarios")
def scenarios() -> list[str]:
    return TICKETS


@app.get("/incidents")
def incidents() -> list[Incident]:
    return store.recent()


@app.post("/incidents", status_code=201)
def create(body: Intake) -> Incident:
    i = Incident(**body.model_dump())
    i.ticket = redact(i.ticket)
    store.save(i, None)
    return i


@app.get("/incidents/{key}")
def get(key: str) -> Incident:
    i = store.get(key)
    if not i:
        raise HTTPException(404, "Unknown incident")
    return i


def transition(i: Incident, previous: str):
    try:
        store.save(i, previous)
    except ValueError:
        raise HTTPException(409, "Invalid state transition")


@app.post("/incidents/{key}/execute")
async def execute(key: str) -> Incident:
    i = get(key)
    history = store.history()
    i.status = "running"
    transition(i, "created")
    await investigate(i, history, store.save)
    transition(i, "running")
    return i


@app.get("/incidents/{key}/evidence")
def evidence(key: str) -> dict:
    return get(key).evidence


@app.get("/incidents/{key}/trace")
def trace(key: str) -> list[Call]:
    return get(key).trace


class Decision(BaseModel):
    approve: StrictBool


@app.post("/incidents/{key}/decision")
def decision(key: str, body: Decision) -> Incident:
    try:
        i = decide(get(key), body.approve)
    except ValueError:
        raise HTTPException(409, "No pending proposal")
    transition(i, "review")
    return i


@app.get("/knowledge")
def knowledge(q: str = Query(min_length=1, max_length=200)) -> list[dict]:
    return retrieve.invoke({"query": redact(q), "history": store.history()})


@app.get("/history")
def history() -> list[dict]:
    return store.history()


def directory():
    return Path(os.getenv("RESOLVE_REPORTS", "data/reports"))


@app.post("/evaluations")
async def run(mode: Mode = "offline") -> Results:
    if lock.locked():
        raise HTTPException(409, "Evaluation already running")
    async with lock:
        result = await evaluate(mode)
        export(result, directory())
        return result


@app.get("/evaluations")
def latest(mode: Mode = "offline") -> Results:
    path = directory() / (mode + ".json")
    if not path.exists():
        path = Path("reports") / (mode + ".json")
    if not path.exists():
        raise HTTPException(404, "No evaluation yet")
    return Results.model_validate_json(path.read_text(encoding="utf8"))
