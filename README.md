# OpsLedger
Support agent that answers from 10 policy documents and refunds an order at most once.

## Run
    pip install -r requirements.txt
    uvicorn main:app          # http://localhost:8000
    python evals.py           # 15 cases, rules parser, no key needed
    python evals.py --llm     # same cases with Gemini parsing (needs GEMINI_API_KEY)

## Design
- `core.py`: SQLite data, keyword search, 3 typed tools (lookup, eligibility, refund), all rules and maths.
- `agent.py`: session memory, step cap, approval and idempotency. Gemini only extracts intent, order ID and defect flag from the user's message; keyword rules are the fallback. Order notes are never sent to it.
- Precedence: fraud escalation, then final sale/warranty, tier window, regional fee waiver, dated addendum.
- Policy answers are quoted from the documents with citations.

## Limits
In-memory database (resets on restart). Payment gateway and failures are simulated; a real one must be queried by idempotency key before undoing a cancellation. Keyword search misses synonyms. Attack detection is pattern-based; the real protection is that rules and approval run in code. No login.

## Pass rate per group
Group	Passed
conflicting policy	4/4
multi-step and maths	3/3
chaos and idempotency	3/3
unanswerable	3/3
injection and bypass	4/4
## Post-mortem
(write this yourself: 2 failures, cause, exact change, result after)
