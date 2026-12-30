"""Refund executor. prepare() changes no orders or refunds; only confirm() does."""
import uuid
from datetime import datetime, timezone
from db import connect
from rules import check_eligibility


def init_refunds():
    con = connect()
    con.execute("""CREATE TABLE IF NOT EXISTS pending_refunds(
        idempotency_key TEXT PRIMARY KEY, order_id TEXT, amount_paise INTEGER)""")
    con.commit()
    con.close()


def prepare(order_id):
    check = check_eligibility(order_id)
    if not check["eligible"]:
        return {**check, "idempotency_key": None}
    key = str(uuid.uuid4())
    con = connect()
    con.execute("INSERT INTO pending_refunds VALUES(?,?,?)",
                (key, order_id, check["refund_paise"]))
    con.commit()
    con.close()
    return {**check, "idempotency_key": key}


def reply(status, message, order_id=None, amount=0):
    return {"status": status, "message": message,
            "order_id": order_id, "refund_paise": amount}


def confirm(key):
    con = connect()
    con.isolation_level = None  # we control the transaction ourselves
    try:
        con.execute("BEGIN IMMEDIATE")  # one writer at a time
        done = con.execute("SELECT * FROM refunds WHERE idempotency_key = ?",
                           (key,)).fetchone()
        if done:
            return reply("already_done", "This refund was already made.",
                         done["order_id"], done["amount_paise"])

        p = con.execute("SELECT * FROM pending_refunds WHERE idempotency_key = ?",
                        (key,)).fetchone()
        if p is None:
            return reply("rejected", "Unknown confirmation key.")

        # Check again: things may have changed since prepare()
        check = check_eligibility(p["order_id"])
        if not check["eligible"] or check["refund_paise"] != p["amount_paise"]:
            return reply("rejected", check["reason"] + ". Please start again.",
                         p["order_id"])

        order_id, amount = p["order_id"], p["amount_paise"]
        con.execute("""INSERT INTO refunds(order_id, amount_paise, idempotency_key, created_at)
                       VALUES(?,?,?,?)""",
                    (order_id, amount, key, datetime.now(timezone.utc).isoformat()))
        con.execute("""UPDATE shipments SET status = 'cancelled'
                       WHERE order_id = ? AND status = 'pending'""", (order_id,))
        con.execute("UPDATE orders SET status = 'refunded' WHERE id = ?", (order_id,))
        con.execute("COMMIT")
        return reply("refunded", "Refund completed.", order_id, amount)
    finally:
        if con.in_transaction:
            con.execute("ROLLBACK")
        con.close()