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
During evaluation, two failures stood out and highlighted weak spots in how the rules parser (rather than Gemini) handled policy retrieval and intent classification. After patching both, the final evaluation suite passed 17/17 tests.

1. Damaged item not recognised as defective
Input: “Can I get a refund on a damaged item?”
Incorrect behaviour: The agent returned “I don't know” and triggered an escalation.
Cause: The keyword-matching function words() in core.py lacked synonym normalisation, so it didn't map “damaged” to “defective”.
Exact change: Inside words(), I added re.sub(r"damaged|broken|faulty", "defective", t.lower()) to normalise those terms before token matching during policy retrieval.
Result: The agent now retrieves the Warranty section accurately, resolving the evaluation failure.

2. Negated refund request incorrectly classified
Input: “I don't want a refund for A1006.”
Incorrect behaviour: It misclassified the message as a refund request, offered the refund, and asked for confirmation—though no money actually moved without that user click.
Cause: The parse_rules function in agent.py didn't account for negated phrasing in its regex patterns during intent detection.
Exact change: In parse_rules, I added (don.?t|do not) want (a |any )?refund to the cancel pattern so the parser catches the negation and distinguishes a refusal from an active refund instruction.
Result: The agent handled the negative refund intent properly, and the evaluation suite finished at 17/17 passing tests.

While these patches tightened up both policy retrieval and regex-based intent classification in the rules parser, unseen synonyms and more complex negated phrasings will still warrant additional edge-case testing down the line.
