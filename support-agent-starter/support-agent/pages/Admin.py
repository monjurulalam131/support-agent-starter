"""Human support console. Open it from the left menu of the app (page 'Admin').
Login PIN: ADMIN_PIN in .env (default admin123)."""
import json
import os

import streamlit as st

import handoff

st.set_page_config(page_title="Support Console", page_icon="🧑‍💼", layout="wide")
handoff.init()
PIN = os.getenv("ADMIN_PIN", "admin123")

st.title("Human Support Console")

if not st.session_state.get("admin_ok"):
    pin = st.text_input("Admin PIN", type="password")
    if st.button("Log in"):
        if pin == PIN:
            st.session_state.admin_ok = True
            st.rerun()
        else:
            st.error("Wrong PIN.")
    st.caption("Default PIN is admin123. Change it with ADMIN_PIN in the .env file.")
    st.stop()

LABEL = {"customer": "Customer", "bot": "AI bot", "agent": "You (agent)"}


@st.fragment(run_every=4)
def console():
    tickets = handoff.open_tickets()
    st.subheader(f"Open cases: {len(tickets)}")
    if not tickets:
        st.info("No customer is waiting for a human right now. This page refreshes by itself.")
        return
    names = {t["chat_id"]: f"#{t['ticket_no']}  {t['customer_name']}  [{t['status']}]" for t in tickets}
    cid = st.selectbox("Select a case", list(names), format_func=names.get)
    chat = handoff.get_chat(cid)

    left, right = st.columns([2, 1])
    with right:
        st.markdown("**Customer**")
        st.write(chat["customer_name"])
        st.write(f"Contact: **{chat['contact']}**")
        st.caption("Use this phone/email for a follow-up outside the chat if the customer left the page.")
        st.markdown("**Bot's summary**")
        st.write(chat["summary"] or "-")
        st.write(f"Status: `{chat['status']}`   Chat ID: `{cid}`")
        if st.button("Resolve case"):
            handoff.set_status(cid, "resolved")
            st.rerun(scope="fragment")
        if st.button("Hand back to bot"):
            handoff.set_status(cid, "bot")
            st.rerun(scope="fragment")

    with left:
        st.markdown("**Conversation**")
        for m in handoff.get_msgs(cid):
            with st.chat_message("user" if m["sender"] == "customer" else "assistant"):
                st.caption(LABEL[m["sender"]])
                st.write(m["text"])
                if m["meta"]:
                    st.caption("Bot used: " + ", ".join(handoff.tool_names(m["meta"])))
        with st.form("reply_form", clear_on_submit=True):
            text = st.text_area("Reply to customer")
            send = st.form_submit_button("Send reply")
        if send and text.strip():
            handoff.add_msg(cid, "agent", text.strip())
            if chat["status"] == "waiting_human":
                handoff.set_status(cid, "human_active")
            st.rerun(scope="fragment")


console()
