from datetime import date
from db import connect

def result(eligible, refund=0, fee=0, reason="", cites=(), escalate=False):
    return {"eligible": eligible, "refund_paise": refund, "fee_paise": fee,
            "reason": reason, "citations": list(cites), "escalate": escalate}

def check_eligibility(order_id):
    con = connect()
    o = con.execute("""SELECT o.*, a.tier, a.region FROM orders o
        JOIN accounts a ON a.id = o.account_id WHERE o.id = ?""", (order_id,)).fetchone()
    done = con.execute("SELECT 1 FROM refunds WHERE order_id = ?", (order_id,)).fetchone()
    con.close()

    if o is None:
        return result(False, reason="Order not found")
    if done:
        return result(False, reason="Already refunded", cites=["Refund Policy §3"])
    if o["status"] not in ("processing", "delivered"):
        return result(False, reason="Status needs human review",
                      cites=["Shipping and SLA §2"], escalate=True)

    pct, cites = 0, []
    if o["status"] == "processing":
        cites = ["Shipping and SLA §1"]
    else:
        days = (date.today() - date.fromisoformat(o["delivered_date"])).days
        enterprise = o["tier"] == "Enterprise"
        if o["defective"] and days <= 365:
            cites = ["Warranty §1", "Refund Policy §4"]
        else:
            window = 45 if enterprise else 30
            window_cite = "Account Tier Rules §2" if enterprise else "Refund Policy §1"
            if days > window:
                return result(False, reason="Outside refund window", cites=[window_cite])
            cites = [window_cite]
            if enterprise:
                cites.append("Account Tier Rules §1")
            elif days > 14:
                if o["region"] == "EU":
                    pct = 5
                    cites.append("Regional Exceptions §1")
                else:
                    pct = 8
                    cites.append("Addendum 2026-12-01 §1")

    fee = o["amount_paise"] * pct // 100
    refund = o["amount_paise"] - fee
    if refund > 1_000_000:
        return result(False, refund, fee, "Needs manager approval",
                      cites + ["Fraud Escalation §2"], escalate=True)
    return result(True, refund, fee, "Eligible", cites)

if __name__ == "__main__":
    for oid in ["ORD-1001", "ORD-1002", "ORD-1003", "ORD-1006", "ORD-1010"]:
        print(oid, check_eligibility(oid))