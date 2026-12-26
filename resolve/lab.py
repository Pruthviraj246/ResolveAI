"""Disposable order service. Each replay gets independent settings, logs and SQLite."""

import asyncio
import sqlite3
import traceback
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

TICKETS = [
    "Opening order 42 returns an internal error after the pricing rollout.",
    "My saved session stopped loading orders. The portal reports 401.",
    "Our new support operator gets Forbidden on order details.",
    "The link in my receipt leads to an order that cannot be found.",
    "Batch sync stopped midway with too many requests.",
    "The order page says temporarily unavailable during fulfillment.",
    "The order spinner never finishes before the client deadline.",
    "Submitting the order lookup from our integration returns a parse error.",
    "After redeployment, order lookup reports a server error.",
    "No orders open on the new database worker. Health is degraded.",
    "The latest release breaks order lookup with a server error.",
    "Order 42 opens without a customer, blocking dispatch.",
    "Yesterday the order page flickered once. I cannot reproduce it.",
]


class Selection(BaseModel):
    case: int = Field(ge=1, le=len(TICKETS), strict=True)


# Replace exactly one input for a counterfactual replay.
PATCHES = {
    "guard_divisor": {"units": 1},
    "renew_session": {"session": "active"},
    "grant_reader": {"reader": True},
    "correct_link": {"order": 42},
    "wait_window": {"remaining": 1},
    "restore_inventory": {"inventory": True},
    "reduce_delay": {"delay": 0},
    "serialize_json": {"payload": '{"detail":true}'},
    "set_region": {"region": "west"},
    "restore_pool": {"connected": True},
    "use_column": {"column": "amount"},
    "restore_customer": {"customer": True},
}
FAULTS = [
    {"units": 0},
    {"session": "expired"},
    {"reader": False},
    {"order": 404},
    {"remaining": 0},
    {"inventory": False},
    {"delay": 0.35},
    {"payload": '{"detail":'},
    {"region": None},
    {"connected": False},
    {"column": "price"},
    {"customer": False},
    {},
]


class Lab:
    def __init__(self, case: int, action: str | None = None):
        Selection(case=case)
        cfg = {k: v for patch in PATCHES.values() for k, v in patch.items()}
        cfg.update(FAULTS[case - 1])
        if action:
            cfg.update(PATCHES[action])
        self.cfg = cfg
        self.logs = []
        self.db = db = sqlite3.connect(":memory:", check_same_thread=False)
        db.executescript("""
    CREATE TABLE customers(id INTEGER PRIMARY KEY,name TEXT);
    CREATE TABLE orders(id INTEGER PRIMARY KEY,customer_id INTEGER,amount INTEGER);
    INSERT INTO orders VALUES(42,7,120);
    """)
        if cfg["customer"]:
            db.execute("INSERT INTO customers VALUES(7,'Ada')")
        db.commit()
        db.execute("PRAGMA query_only=ON")
        self.app = app = FastAPI(title="Parcel / orders")

        @app.get("/health")
        async def health():
            return {
                "database": cfg["connected"]
                and bool(db.execute("SELECT 1").fetchone()),
                "inventory": cfg["inventory"],
                "configured": bool(cfg["region"]),
            }

        @app.post("/orders/{order_id}")
        async def lookup(order_id: int, request: Request):
            rid = uuid4().hex

            def log(message, level="INFO", stack=""):
                self.logs.append(
                    dict(
                        time=datetime.now(timezone.utc).isoformat(),
                        request_id=rid,
                        level=level,
                        message=message,
                        stack=stack,
                    )
                )

            def fail(status, message, stack="", headers=None):
                log(message, "ERROR", stack)
                return JSONResponse({"error": "lookup failed"}, status, headers=headers)

            log(f"lookup order {order_id}")
            if request.headers.get("authorization") != "Bearer active":
                return fail(401, "session expired")
            if not cfg["reader"]:
                return fail(403, "orders.read denied")
            if not cfg["remaining"]:
                return fail(429, "quota exhausted", headers={"Retry-After": "30"})
            try:
                await request.json()
            except ValueError:
                return fail(400, "JSON decode failed")
            if not cfg["region"]:
                return fail(500, "ORDER_REGION absent")
            if not cfg["inventory"]:
                return fail(503, "inventory offline")
            if cfg["delay"]:
                log("inventory wait", "WARN")
                await asyncio.sleep(cfg["delay"])
            try:
                if not cfg["connected"]:
                    raise sqlite3.OperationalError("pool disconnected")
                row = db.execute(
                    f"SELECT customer_id,{cfg['column']} FROM orders WHERE id=?",
                    (order_id,),
                ).fetchone()
                if not row:
                    return fail(404, "order not found")
                customer = db.execute(
                    "SELECT name FROM customers WHERE id=?", (row[0],)
                ).fetchone()
                if not customer:
                    return fail(500, "customer join empty")
                return {
                    "id": order_id,
                    "customer": customer[0],
                    "unit_price": row[1] / cfg["units"],
                }
            except (sqlite3.Error, ZeroDivisionError) as exc:
                return fail(
                    500,
                    str(exc),
                    traceback.format_exc(limit=1).replace(__file__, "lab.py"),
                )
