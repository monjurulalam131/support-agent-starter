"""Customer chat page with human handoff.

Run:  streamlit run app.py
The human agent uses the 'Admin' page (left menu) of the same app.
"""
import json

import streamlit as st

import db
import handoff
from agent import run_agent, get_client

st.set_page_config(page_title="NestMart Support", page_icon="🛍️")
handoff.init()

AVATAR = {"customer": "🧑", "bot": "🤖", "agent": "🧑‍💼"}

# ---------- start screen: we need a way to reach the customer ----------
if "chat_id" not in st.session_state:
    st.title("NestMart Customer Support")
    st.caption("Please tell us how a human agent can reach you if we need to follow up.")
    with st.form("start"):
        name = st.text_input("Your name")
        contact = st.text_input("Phone or email")
        go = st.form_submit_button("Start chat")
    if go:
        if not name.strip() or not contact.strip():
            st.error("Please enter your name and a phone number or email.")
        else:
            db.init_db()   # fresh demo shop data for every new chat
            st.session_state.chat_id = handoff.new_chat(name.strip(), contact.strip())
            st.session_state.history = []
            st.session_state.client = get_client()
            st.rerun()
    st.stop()

cid = st.session_state.chat_id
st.title("NestMart Customer Support")
st.caption("AI agent with tools: order lookup, FAQ search, refunds, human escalation")

with st.sidebar:
    st.write(f"Chat ID: `{cid}`")
    if st.button("Start a new chat"):
        for k in ("chat_id", "history", "client"):
            st.session_state.pop(k, None)
        st.rerun()


@st.fragment(run_every=3)
def show_chat():
    """Re-reads the chat from the database every 3 seconds, so human replies appear on their own."""
    chat = handoff.get_chat(cid)
    for m in handoff.get_msgs(cid):
        who = "user" if m["sender"] == "customer" else "assistant"
        with st.chat_message(who, avatar=AVATAR[m["sender"]]):
            if m["sender"] == "agent":
                st.caption("Human support agent")
            st.write(m["text"])
            if m["meta"]:
                with st.expander("Tools used"):
                    for c in json.loads(m["meta"]):
                        st.code(f"{c['name']}({c['args']})\n-> {c['result']}")
    status = chat["status"]
    if status == "waiting_human":
        st.info(f"Your case was passed to our human support team (ticket #{chat['ticket_no']}). "
                "Please stay on this page: an agent will reply here. You can add more details meanwhile.")
    elif status == "human_active":
        st.success("A human support agent has joined this chat.")
    elif status == "resolved":
        st.warning("This case has been marked resolved. Start a new chat from the left menu if you need more help.")


show_chat()
status_now = handoff.get_chat(cid)["status"]
prompt = st.chat_input("Ask about an order, refund, delivery...", disabled=(status_now == "resolved"))

if prompt:
    handoff.add_msg(cid, "customer", prompt)
    if status_now == "bot":          # while a human is handling the case, the bot stays silent
        with st.chat_message("user", avatar=AVATAR["customer"]):
            st.write(prompt)
        with st.spinner("Thinking..."):
            res = run_agent(prompt, history=st.session_state.history, client=st.session_state.client)
        st.session_state.history = res["history"]
        meta = json.dumps(res["tool_calls"], default=str) if res["tool_calls"] else None
        handoff.add_msg(cid, "bot", res["reply"], meta)
        esc = [c for c in res["tool_calls"] if c["name"] == "escalate_to_human"]
        if esc:
            handoff.set_status(cid, "waiting_human", summary=esc[-1]["args"].get("summary", ""))
    st.rerun()
