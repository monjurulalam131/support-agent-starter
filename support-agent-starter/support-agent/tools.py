"""The four tools the agent can call + their schemas (OpenAI function-calling format)."""
import json
import re
from datetime import date

from config import FAQ_PATH, TODAY
from db import get_conn

REFUND_WINDOW_DAYS = 14
APPROVAL_LIMIT = 200.0


def _get_order(order_id):
    try:
        oid = int(str(order_id).strip().lstrip("#"))
    except (ValueError, TypeError):
        return None
    conn = get_conn()
    row = conn.execute("SELECT * FROM orders WHERE order_id = ?", (oid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def lookup_order(order_id):
    row = _get_order(order_id)
    if not row:
        return {"found": False, "message": f"No order with ID {order_id} exists."}
    meaning = "actual delivery date" if row["status"] in ("Delivered", "Refunded") else "expected delivery date"
    row["delivery_date_meaning"] = meaning if row["delivery_date"] else "no delivery (order cancelled)"
    return {"found": True, **row}


def create_refund_request(order_id, reason):
    row = _get_order(order_id)
    if not row:
        return {"ok": False, "reason": "Order not found."}
    if row["status"] == "Refunded":
        return {"ok": False, "reason": "This order has already been refunded."}
    if row["status"] != "Delivered":
        return {"ok": False, "reason": f"Order status is {row['status']}. Refunds are only possible for delivered orders."}
    days = (TODAY - date.fromisoformat(row["delivery_date"])).days
    if days > REFUND_WINDOW_DAYS:
        return {"ok": False, "reason": f"Delivered {days} days ago. Refunds must be requested within {REFUND_WINDOW_DAYS} days of delivery."}
    if row["total"] > APPROVAL_LIMIT:
        return {"ok": False, "requires_human_approval": True,
                "reason": "Orders above $200 need manager approval. Escalate this case to a human."}
    conn = get_conn()
    if conn.execute("SELECT 1 FROM refund_requests WHERE order_id = ?", (row["order_id"],)).fetchone():
        conn.close()
        return {"ok": False, "reason": "A refund request for this order already exists."}
    cur = conn.execute("INSERT INTO refund_requests (order_id, reason, amount) VALUES (?,?,?)",
                       (row["order_id"], str(reason), row["total"]))
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return {"ok": True, "refund_id": f"R-{rid:04d}", "amount": row["total"],
            "message": "Refund request recorded. The money arrives within 5-7 business days."}


def escalate_to_human(summary):
    conn = get_conn()
    cur = conn.execute("INSERT INTO escalations (summary) VALUES (?)", (str(summary),))
    conn.commit()
    tid = cur.lastrowid
    conn.close()
    return {"ok": True, "ticket_id": f"T-{tid:04d}",
            "message": "Case passed to the human support team. They will contact the customer."}


# ---------- FAQ search (simple keyword matching, no vector database needed) ----------
_STOP = {"the", "a", "an", "is", "are", "do", "does", "you", "your", "i", "my", "can", "to", "of", "for",
         "and", "or", "in", "on", "it", "how", "what", "which", "me", "we", "have", "any", "there", "be", "that"}


def _tokens(text):
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w not in _STOP and len(w) > 1:
            out.add(w[:4])   # crude stemming: compare first 4 letters (ship/shipping, return/returns)
    return out


def _load_faq():
    entries = []
    for block in FAQ_PATH.read_text(encoding="utf-8").split("## ")[1:]:
        title, _, body = block.partition("\n")
        entries.append({"title": title.strip(), "text": body.strip()})
    return entries


def search_faq(query):
    q = _tokens(query)
    scored = []
    for e in _load_faq():
        score = 2 * len(q & _tokens(e["title"])) + len(q & _tokens(e["text"]))
        if score > 0:
            scored.append((score, e))
    scored.sort(key=lambda x: -x[0])
    if not scored:
        return {"found": False, "message": "No relevant FAQ entry found."}
    return {"found": True, "results": [{"title": e["title"], "text": e["text"]} for _, e in scored[:2]]}


TOOLS = {
    "lookup_order": lookup_order,
    "search_faq": search_faq,
    "create_refund_request": create_refund_request,
    "escalate_to_human": escalate_to_human,
}


def run_tool(name, args):
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"Unknown tool {name}"}
    try:
        return fn(**args)
    except TypeError as e:
        return {"error": f"Bad arguments: {e}"}
    except Exception as e:  # keep the agent alive on any tool error
        return {"error": str(e)}


def _fn(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": required}}}


TOOL_SCHEMAS = [
    _fn("lookup_order", "Get the details and status of an order by its ID.",
        {"order_id": {"type": "string", "description": "The order ID, e.g. 1001"}}, ["order_id"]),
    _fn("search_faq", "Search the shop's FAQ and policies (delivery, returns, refunds, payment, warranty, discounts, hours).",
        {"query": {"type": "string", "description": "Short search query"}}, ["query"]),
    _fn("create_refund_request", "Create a refund request for a delivered order. The system checks the refund policy itself.",
        {"order_id": {"type": "string"}, "reason": {"type": "string", "description": "The customer's reason"}},
        ["order_id", "reason"]),
    _fn("escalate_to_human", "Pass the case to the human support team with a short summary (include the order ID if known).",
        {"summary": {"type": "string"}}, ["summary"]),
]
