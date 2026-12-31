from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import agent, core

app = FastAPI()
class Chat(BaseModel):
    session: str = Field(max_length=64)
    message: str = Field(max_length=500)
class Approve(BaseModel):
    session: str
    key: str
    chaos: bool = False

@app.get("/")
def home(): return FileResponse(Path(__file__).parent / "static" / "index.html")
@app.post("/chat")
def chat(c: Chat): return agent.chat(c.session, c.message)
@app.post("/approve")
def approve(a: Approve): return agent.approve(a.session, a.key, a.chaos)
@app.post("/reset")
def reset():
    with agent.lock:
        core.reset()
        for d in (agent.sessions, agent.pending, agent.done, core.attempts): d.clear()
    return {"ok": True}
@app.get("/data")
def data():
    q = lambda sql: [dict(r) for r in core.db.execute(sql)]
    with agent.lock:
        return {"Orders": q("""SELECT o.id, a.tier, a.region, o.amount_cents/100.0 AS amount, s.status, s.delivered
                    FROM orders o JOIN accounts a ON a.id=o.account JOIN shipments s ON s.order_id=o.id"""),
                "Refunds": q("SELECT order_id, amount_cents/100.0 AS amount, created FROM refunds"),
                "Escalations": q("SELECT order_id, message FROM alerts")}
