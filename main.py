from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict

import refunds
from db import connect, init_db
from rules import check_eligibility

app = FastAPI()
init_db()
refunds.init_refunds()

POLICY_DIR = Path(__file__).parent / "docs"


class PrepareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str


class ConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idempotency_key: str


def query(sql):
    con = connect()
    rows = con.execute(sql).fetchall()
    con.close()
    return [dict(r) for r in rows]


@app.get("/")
def home():
    return {"message": "OpsLedger is running"}


@app.get("/orders")
def orders():
    return query("SELECT id, account_id, item, amount_paise, status FROM orders")


@app.get("/refunds")
def refund_list():
    return query("SELECT order_id, amount_paise, created_at FROM refunds")


@app.get("/check/{order_id}")
def check(order_id: str):
    return check_eligibility(order_id)


@app.get("/policies")
def policies():
    return [{"name": f.stem, "text": f.read_text(encoding="utf-8")}
            for f in sorted(POLICY_DIR.glob("*.md"))]


@app.post("/refund/prepare")
def refund_prepare(req: PrepareRequest):
    return refunds.prepare(req.order_id)


@app.post("/refund/confirm")
def refund_confirm(req: ConfirmRequest):
    return refunds.confirm(req.idempotency_key)