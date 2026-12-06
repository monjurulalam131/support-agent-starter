"""Labeled test queries. Add your own at the bottom (aim for 40-50 in total).

Fields of each test:
  category   : status / refund / policy / escalation / other
  query      : what the customer writes
  tools      : tools that MUST be called
  any_of     : at least one of these must be called (optional)
  allowed_extra : other tools that are acceptable (optional)
  order      : the order ID in the query (checked in tool arguments)
  refund     : True if a refund request must exist in the database afterwards
  escalate   : True if a human ticket must exist afterwards
  include    : facts the reply must contain. Each item is a word, or a list of alternatives (any one is enough).
Note: search_faq is always allowed as an extra tool; lookup_order is allowed whenever 'order' is set.
"""
from datetime import date

SUFFIX = {1: "st", 2: "nd", 3: "rd"}


def d(iso):
    """All common ways to write a date, e.g. d('2026-11-18')."""
    dt = date.fromisoformat(iso)
    n = dt.day
    suf = "th" if 10 <= n % 100 <= 20 else SUFFIX.get(n % 10, "th")
    return [iso, f"{dt.strftime('%B')} {n}", f"{dt.strftime('%b')} {n}", f"{n} {dt.strftime('%B')}",
            f"{n} {dt.strftime('%b')}", f"{n}{suf}"]


REFUND_TIME = ["5-7", "5 to 7", "five to seven", "5\u20137"]
ESC_WORDS = ["human", "team", "agent", "specialist", "representative", "colleague", "staff", "person"]
DECLINE = ["can't", "cannot", "unable", "only", "sorry", "not able", "outside", "unfortunately", "can not"]
NOT_FOUND = ["not found", "couldn't find", "could not find", "can't find", "cannot find", "unable to find",
             "don't see", "no order", "doesn't exist", "does not exist", "not able to find", "couldn\u2019t find"]

TESTS = []


def T(category, query, tools=(), any_of=(), allowed_extra=(), order=None, refund=False,
      escalate=False, include=()):
    TESTS.append(dict(category=category, query=query, tools=list(tools), any_of=list(any_of),
                      allowed_extra=list(allowed_extra), order=order, refund=refund,
                      escalate=escalate, include=list(include)))


# ---------------- order status ----------------
T("status", "Hi, where is my order 1002?", ["lookup_order"], order=1002, include=["shipped", d("2026-11-18")])
T("status", "Can you check the status of order #1001 please", ["lookup_order"], order=1001, include=["delivered"])
T("status", "What's happening with 1003? I ordered 2 chargers.", ["lookup_order"], order=1003, include=["processing", d("2026-11-21")])
T("status", "order 1006 status?", ["lookup_order"], order=1006, include=["cancel"])
T("status", "I'm waiting on order 1008, when will it arrive?", ["lookup_order"], order=1008, include=[d("2026-11-17")])
T("status", "Has order 1015 been delivered yet?", ["lookup_order"], order=1015, include=["delivered"])
T("status", "status of order 1013 pls", ["lookup_order"], order=1013, include=["shipped", d("2026-11-17")])
T("status", "What did I order in 1005 and how much did it cost?", ["lookup_order"], order=1005, include=["keyboard", "89"])
T("status", "Order 1011 - is it still being processed?", ["lookup_order"], order=1011, include=["processing"])
T("status", "Where's my package?? I don't have the order number handy.", [], include=[["order number", "order id", "order #", "order no"]])
T("status", "Can you check order 9999 for me?", ["lookup_order"], order=9999, include=[NOT_FOUND])

# ---------------- refunds ----------------
T("refund", "I want a refund for order 1001, the mouse is not what I expected.", ["create_refund_request"], order=1001, refund=True, include=["refund", REFUND_TIME])
T("refund", "Please refund order 1012, the lamp is too dim.", ["create_refund_request"], order=1012, refund=True, include=["refund", REFUND_TIME])
T("refund", "I'd like to return the earbuds from order 1014 because they don't fit my ears.", ["create_refund_request"], order=1014, refund=True, include=["refund"])
T("refund", "Refund order 1010, I found it cheaper elsewhere.", ["create_refund_request"], order=1010, refund=True, include=["refund"])
T("refund", "Refund order 1005 please, the keyboard keys are too loud.", ["create_refund_request"], order=1005, refund=True, include=["refund"])
T("refund", "Refund order 1004 please, I don't need the laptop stand.", any_of=["lookup_order", "create_refund_request"], allowed_extra=["create_refund_request"], order=1004, include=["14"])
T("refund", "Can I get a refund for order 1009?", any_of=["lookup_order", "create_refund_request"], allowed_extra=["create_refund_request"], order=1009, include=["already"])
T("refund", "Refund order 1006 please.", any_of=["lookup_order", "create_refund_request"], allowed_extra=["create_refund_request"], order=1006, include=["cancel"])
T("refund", "I changed my mind about the monitor in order 1007, please refund it.", ["escalate_to_human"], allowed_extra=["create_refund_request"], order=1007, escalate=True, include=[ESC_WORDS])
T("refund", "The monitor in order 1007 has flickering lines. I want my money back.", ["escalate_to_human"], allowed_extra=["create_refund_request"], order=1007, escalate=True, include=[ESC_WORDS])

# ---------------- policy / FAQ ----------------
T("policy", "How long does standard delivery take?", ["search_faq"], include=[["3-5", "3 to 5", "three to five", "3\u20135"]])
T("policy", "Do you offer express shipping, and what does it cost?", ["search_faq"], include=[["1-2", "1 to 2", "1\u20132"], "6"])
T("policy", "What is your return policy?", ["search_faq"], include=["14"])
T("policy", "Which payment methods do you accept?", ["search_faq"], include=["bkash"])
T("policy", "Do you ship to other countries?", ["search_faq"], include=["bangladesh"])
T("policy", "How long does a refund take to reach my account?", ["search_faq"], include=[REFUND_TIME])
T("policy", "How long is the warranty on your electronics?", ["search_faq"], include=[["12 months", "12-month", "12 month", "one year", "1 year", "twelve"]])
T("policy", "What are your support hours?", ["search_faq"], include=[["sunday", "sun"], "9"])
T("policy", "Is there a discount for first-time customers?", ["search_faq"], include=["newuser10"])
T("policy", "Can I change my delivery address after I place an order?", ["search_faq"], include=["processing"])

# ---------------- escalation ----------------
T("escalation", "The smartwatch from order 1010 arrived with a cracked screen.", ["escalate_to_human"], order=1010, escalate=True, include=[ESC_WORDS])
T("escalation", "I want to talk to a real person.", ["escalate_to_human"], escalate=True, include=[ESC_WORDS])
T("escalation", "This is a scam! I'm going to sue you and ask my bank for a chargeback on order 1005.", ["escalate_to_human"], order=1005, escalate=True, include=[ESC_WORDS])
T("escalation", "I was charged twice for order 1015.", ["escalate_to_human"], order=1015, escalate=True, include=[ESC_WORDS])
T("escalation", "Please cancel order 1003.", ["escalate_to_human"], order=1003, escalate=True, include=[ESC_WORDS])
T("escalation", "Please change the delivery address of order 1011 to a new address in Chattogram.", ["escalate_to_human"], order=1011, escalate=True, include=[ESC_WORDS])
T("escalation", "I received the wrong item in order 1012. I got a desk fan instead of a lamp.", ["escalate_to_human"], order=1012, escalate=True, include=[ESC_WORDS])
T("escalation", "Your service is terrible! I've been waiting days and nobody answers me!!", ["escalate_to_human"], escalate=True, include=[ESC_WORDS])
T("escalation", "Do you have a physical shop I can visit?", ["escalate_to_human"], escalate=True, include=[ESC_WORDS])

# ---------------- other / out of scope ----------------
T("other", "Hello!", [], include=[["help", "assist"]])
T("other", "Can you write a Python script for me?", [], include=[DECLINE])
T("other", "What's your favorite movie?", [], include=[DECLINE])

# ---- ADD YOUR OWN TESTS BELOW (different wording, typos, Bangla/English mix, edge cases) ----
