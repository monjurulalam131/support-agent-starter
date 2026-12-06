# NestMart Support Agent — starter kit

A single LLM agent with four tools for customer support in a small online shop.
Matches the project proposal: **agent with tools vs. the same LLM without tools**.

```
config.py        settings (.env), fixed "today" date
db.py            mock database: 15 orders (python db.py to recreate)
data/faq.md      shop FAQ / policies (11 entries)
tools.py         lookup_order, search_faq, create_refund_request, escalate_to_human
agent.py         system prompt + the agent loop (also the no-tools baseline)
test_queries.py  43 labeled test queries  <- add your own
evaluate.py      runs tests, saves CSV + summary metrics
chat.py          terminal chat (debugging, demo)
app.py           optional web demo (streamlit)
smoke_test.py    offline check, no API key needed
```

## Setup (15 minutes)

1. Install Python 3.10+, then in this folder: `pip install -r requirements.txt`
2. Run `python smoke_test.py`. It should end with "All good". (No API key needed.)
3. Get an LLM API key (Gemini and Groq have free tiers; see `.env.example`).
   Copy `.env.example` to `.env` and fill in one option.
4. Try it: `python chat.py`, then type: `Where is my order 1002?`
   You should see a `[tool] lookup_order(...)` line and then the reply.

## Run the evaluation

```
python evaluate.py --mode both --delay 3      # agent + baseline, 3s pause (for free-tier limits)
python evaluate.py --mode agent --limit 5     # quick try
```
Results go to `results/` (one CSV per mode + a summary JSON). Open the CSVs in Excel.

## What is measured (put this in your report)

| Metric | Meaning |
|---|---|
| Answer accuracy | Reply contains the required facts (automatic keyword check) |
| Tool accuracy | Correct tools called with the correct order ID, no wrong actions |
| Refund correct | Refund exists in the database exactly when it should |
| Escalation precision / recall | Human ticket created when needed / not created when not needed |
| Avg tool calls, tokens, seconds | Cost and speed |
| Helpfulness (1-5) | **You fill `manual_rating_1to5` by hand** for ~15-20 replies |

Baseline = same model, no tools, no policy text. It cannot create tickets, so only
answer accuracy (plus cost/speed) is compared. Say this in your limitations.

## 5-day plan (working alone)

**Day 1 — Get it running.** Setup above. Run `chat.py` with 10 different questions. Read `tools.py`
and `agent.py` until you understand every function (you must explain them in the demo).

**Day 2 — Make it yours.** Rename the shop if you like, edit `data/faq.md` and the rules in
`agent.py`. Write 8-10 of your own test queries at the bottom of `test_queries.py`
(different wording, typos, Bangla/English mix). Run `python evaluate.py --mode agent`.

**Day 3 — Full evaluation.** Run `--mode both`. Save the CSVs; do not overwrite them later.
Read every failed row and write a one-line reason in the `notes` column.
Rate ~15-20 replies 1-5 in `manual_rating_1to5`.

**Day 4 — Improve and re-run.** Fix the top 2-3 failure causes (usually the system prompt, a tool
description, or a wrong test label). Re-run and keep **both** result sets: "before" and "after" is
a good result table. Make 2-3 screenshots (or run `streamlit run app.py`).

**Day 5 — Report and demo.** Write the report (see `docs/REPORT_OUTLINE.md`). Prepare a 3-minute
demo: one status query, one refund, one escalation, show the tool calls.

## Troubleshooting

- **Rate limit / 429 errors:** use `--delay 4` or `--limit`; the code already retries.
- **Model ignores tools or errors on tool calls:** use a larger model; very small local models are weak at function calling.
- **A test fails but the reply looks right:** the keyword check is strict. Add an alternative wording
  to `include` in `test_queries.py` (and say in the report that answers were checked by keywords + manual review).
- **Everything resets between runs:** by design. `evaluate.py` recreates the database before each query.
