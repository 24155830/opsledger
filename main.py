from fastapi import FastAPI
from db import connect, init_db

app = FastAPI()
init_db()

@app.get("/")
def home():
    return {"message": "OpsLedger is running"}

@app.get("/orders")
def orders():
    con = connect()
    rows = con.execute(
        "SELECT id, account_id, item, amount_paise, status FROM orders").fetchall()
    con.close()
    return [dict(r) for r in rows]
from rules import check_eligibility   # put with the other imports

@app.get("/check/{order_id}")         # put below your /orders route
def check(order_id: str):
    return check_eligibility(order_id)
from pathlib import Path

POLICY_DIR = Path(__file__).parent / "docs"   # change "docs" to your policy folder

@app.get("/policies")
def policies():
    return [{"name": f.stem, "text": f.read_text(encoding="utf-8")}
            for f in sorted(POLICY_DIR.glob("*.md"))]   # change to *.txt if neededgit add main.py docs
