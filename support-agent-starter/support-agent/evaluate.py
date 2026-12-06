"""Run the test queries and compute metrics.

  python evaluate.py --mode both            # agent and no-tools baseline
  python evaluate.py --mode agent --limit 5 # quick try on the first 5 tests
  python evaluate.py --fake                 # test the pipeline without an API key
"""
import argparse
import csv
import json
import time
from collections import defaultdict
from datetime import datetime

import config
import db
from agent import run_agent, get_client
from test_queries import TESTS


def db_state():
    conn = db.get_conn()
    refunds = conn.execute("SELECT COUNT(*) FROM refund_requests").fetchone()[0]
    tickets = conn.execute("SELECT COUNT(*) FROM escalations").fetchone()[0]
    conn.close()
    return refunds, tickets


def check_tools(case, calls):
    called = {c["name"] for c in calls}
    expected = set(case["tools"])
    allowed = expected | set(case["allowed_extra"]) | {"search_faq"}
    if case["order"]:
        allowed.add("lookup_order")
    ok = expected <= called and called <= allowed
    if case["any_of"] and not (called & set(case["any_of"])):
        ok = False
    if ok and case["order"] and (expected | set(case["any_of"])) & {"lookup_order", "create_refund_request"}:
        ids = [str(c["args"].get("order_id", "")).strip().lstrip("#")
               for c in calls if c["name"] in ("lookup_order", "create_refund_request")]
        ok = bool(ids) and all(i == str(case["order"]) for i in ids)
    return ok


def check_answer(case, reply):
    text = reply.lower()
    if not text.strip():
        return False
    for group in case["include"]:
        alts = [group] if isinstance(group, str) else group
        if not any(a.lower() in text for a in alts):
            return False
    return True


BOOL_FIELDS = ["answer_ok", "tool_ok", "refund_ok", "escalation_ok", "escalated", "should_escalate"]


def load_rows(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k in BOOL_FIELDS:
                r[k] = {"True": True, "False": False}.get(r[k], r[k])
            r["id"] = int(r["id"])
            r["n_tool_calls"] = int(r["n_tool_calls"])
            r["tokens"] = int(r["tokens"])
            r["seconds"] = float(r["seconds"])
            rows.append(r)
    return rows


def save_rows(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def run_mode(mode, tests, client, delay, path):
    use_tools = mode == "agent"
    rows = load_rows(path) if path.exists() else []
    done = {r["id"] for r in rows}
    if done:
        print(f"Resuming {mode}: {len(done)} queries already done in {path.name}")
    for i, case in enumerate(tests, 1):
        if i in done:
            continue
        db.init_db()  # fresh database for every query
        try:
            res = run_agent(case["query"], use_tools=use_tools, client=client)
        except Exception as ex:
            save_rows(path, rows)
            print(f"\nStopped at query {i} ({type(ex).__name__}). {len(rows)} results are saved in {path.name}.")
            print("Wait a few minutes, then run the SAME command again: it continues where it stopped.")
            raise SystemExit(1)
        refunds, tickets = db_state()
        row = {
            "id": i, "mode": mode, "category": case["category"], "query": case["query"],
            "reply": res["reply"].replace("\n", " "),
            "tools_called": ",".join(c["name"] for c in res["tool_calls"]),
            "answer_ok": check_answer(case, res["reply"]),
            "tool_ok": check_tools(case, res["tool_calls"]) if use_tools else "",
            "refund_ok": (refunds > 0) == case["refund"] if use_tools else "",
            "escalation_ok": (tickets > 0) == case["escalate"] if use_tools else "",
            "escalated": tickets > 0 if use_tools else "",
            "should_escalate": case["escalate"],
            "n_tool_calls": len(res["tool_calls"]),
            "tokens": res["prompt_tokens"] + res["completion_tokens"],
            "seconds": res["seconds"],
            "manual_rating_1to5": "",   # fill in by hand for a sample
            "notes": "",
        }
        rows.append(row)
        save_rows(path, rows)           # saved after every query, nothing is lost
        flag = "OK " if row["answer_ok"] and row["tool_ok"] in (True, "") else "BAD"
        print(f"[{mode} {i:02d}/{len(tests)}] {flag} {case['query'][:60]}")
        time.sleep(delay)
    return rows


def pct(n, d):
    return f"{100 * n / d:.1f}%" if d else "n/a"


def summarize(rows, mode):
    n = len(rows)
    s = {"mode": mode, "queries": n,
         "answer_accuracy": pct(sum(r["answer_ok"] for r in rows), n),
         "avg_tool_calls": round(sum(r["n_tool_calls"] for r in rows) / n, 2),
         "avg_tokens": round(sum(r["tokens"] for r in rows) / n),
         "avg_seconds": round(sum(r["seconds"] for r in rows) / n, 2)}
    if mode == "agent":
        s["tool_accuracy"] = pct(sum(r["tool_ok"] for r in rows), n)
        s["refund_correct"] = pct(sum(r["refund_ok"] for r in rows), n)
        tp = sum(1 for r in rows if r["escalated"] and r["should_escalate"])
        fp = sum(1 for r in rows if r["escalated"] and not r["should_escalate"])
        fn = sum(1 for r in rows if not r["escalated"] and r["should_escalate"])
        s["escalation_precision"] = pct(tp, tp + fp)
        s["escalation_recall"] = pct(tp, tp + fn)
        s["escalation_accuracy"] = pct(sum(r["escalation_ok"] for r in rows), n)
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r["answer_ok"])
    s["answer_accuracy_by_category"] = {c: pct(sum(v), len(v)) for c, v in by_cat.items()}
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["agent", "baseline", "both"], default="both")
    ap.add_argument("--limit", type=int, default=0, help="only run the first N tests")
    ap.add_argument("--delay", type=float, default=0.0, help="seconds to wait between queries (free tiers need ~2-4)")
    ap.add_argument("--interval", type=float, default=0.0, help="minimum seconds between API calls (free tiers: try 13)")
    ap.add_argument("--run", default="", help="name of this run; running the same name again resumes it")
    ap.add_argument("--fake", action="store_true", help="use a fake LLM (pipeline test, no API key)")
    args = ap.parse_args()

    tests = TESTS[:args.limit] if args.limit else TESTS
    if args.fake:
        from fake_client import FakeClient
        client = FakeClient()
    else:
        client = get_client()

    import agent
    agent.MIN_INTERVAL = args.interval
    stamp = args.run or datetime.now().strftime("%Y%m%d_%H%M%S")
    summaries = []
    for mode in (["agent", "baseline"] if args.mode == "both" else [args.mode]):
        path = config.ROOT / "results" / f"results_{mode}_{stamp}.csv"
        rows = run_mode(mode, tests, client, args.delay, path)
        print(f"Saved {path}")
        summaries.append(summarize(rows, mode))

    out = config.ROOT / "results" / f"summary_{stamp}.json"
    out.write_text(json.dumps({"model": config.MODEL, "summaries": summaries}, indent=2))
    print("\n===== SUMMARY =====")
    print(json.dumps(summaries, indent=2))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()