"""Offline check that everything is wired correctly. No API key needed:  python smoke_test.py"""
import json

import db
import tools
from agent import run_agent
from evaluate import check_tools, check_answer
from fake_client import FakeClient, make_response
from test_queries import TESTS


def main():
    db.init_db()

    # --- tools ---
    assert tools.lookup_order("1002")["status"] == "Shipped"
    assert tools.lookup_order("#1002")["found"]
    assert tools.lookup_order("9999")["found"] is False
    assert tools.create_refund_request(1001, "test")["ok"] is True
    assert tools.create_refund_request(1001, "again")["ok"] is False          # duplicate
    assert tools.create_refund_request(1014, "test")["ok"] is True            # exactly 14 days
    assert tools.create_refund_request(1004, "test")["ok"] is False           # too old
    assert tools.create_refund_request(1006, "test")["ok"] is False           # cancelled
    assert tools.create_refund_request(1009, "test")["ok"] is False           # already refunded
    assert tools.create_refund_request(1007, "test").get("requires_human_approval")  # over $200
    assert tools.escalate_to_human("test")["ok"]
    print("tools OK")

    # --- FAQ search finds the right entry for each policy test ---
    expect = {
        "How long does standard delivery take?": "Standard delivery",
        "Do you offer express shipping, and what does it cost?": "Express delivery",
        "What is your return policy?": "Return policy",
        "Which payment methods do you accept?": "Payment methods",
        "Do you ship to other countries?": "International shipping",
        "How long does a refund take to reach my account?": "Refund process",
        "How long is the warranty on your electronics?": "Warranty",
        "What are your support hours?": "Support hours",
        "Is there a discount for first-time customers?": "Discounts",
        "Can I change my delivery address after I place an order?": "Order cancellation and changes",
    }
    for q, title in expect.items():
        titles = [r["title"] for r in tools.search_faq(q).get("results", [])]
        assert title in titles, f"FAQ search missed '{title}' for: {q} (got {titles})"
    assert tools.search_faq("Do you have a physical shop I can visit?")["found"] is False
    print("FAQ search OK")

    # --- agent loop with a scripted fake LLM ---
    db.init_db()
    fake = FakeClient([
        make_response(tool_calls=[("lookup_order", json.dumps({"order_id": "1002"}))]),
        make_response("Your order 1002 is shipped and should arrive on November 18."),
    ])
    res = run_agent("Where is my order 1002?", client=fake)
    assert [c["name"] for c in res["tool_calls"]] == ["lookup_order"]
    assert "shipped" in res["reply"].lower()
    case = TESTS[0]
    assert check_tools(case, res["tool_calls"]) and check_answer(case, res["reply"])
    print("agent loop + checkers OK")

    print(f"\nAll good. {len(TESTS)} test queries loaded.")


if __name__ == "__main__":
    main()
