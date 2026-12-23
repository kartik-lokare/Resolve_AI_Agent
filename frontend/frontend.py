import os
import uuid
from urllib.parse import quote

import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")
PUBLIC_API = os.getenv("PUBLIC_API_URL", API)
st.set_page_config(page_title="ResolveAI", layout="wide")


def api(path, body=None):
    headers = {"token": st.session_state.get("token", "")}
    try:
        if body is None:
            res = requests.get(API + path, headers=headers, timeout=120)
        else:
            res = requests.post(API + path, json=body, headers=headers, timeout=120)
    except requests.RequestException:
        st.error("Cannot reach the backend. Start it with: uvicorn app:app --reload")
        st.stop()

    if res.status_code == 401 and path.startswith("/api/approvals"):
        st.session_state.pop("token", None)  # backend restarted, log in again
        st.rerun()

    if not res.ok:
        try:
            st.error(res.json()["detail"])
        except (ValueError, KeyError):
            st.error("Something went wrong. Check the backend terminal.")
        st.stop()

    return res.json()


# ---------- 1. Chat ----------
def chat_page():
    st.header("Chat")
    names = {c["id"]: c["name"] for c in api("/api/customers")}
    customer_id = st.selectbox("Chatting as", list(names), format_func=names.get)

    # Each customer gets a separate chat
    chats = st.session_state.setdefault("chats", {})
    messages = chats.setdefault(customer_id, [])
    sid = st.session_state.setdefault("sid", str(uuid.uuid4()))

    for role, text in messages:
        st.chat_message(role).write(text)

    question = st.chat_input("Ask about your order, refund or a policy")
    if question:
        st.chat_message("user").write(question)
        with st.spinner("Thinking..."):
            data = api("/api/chat", {"session_id": sid, "customer_id": customer_id, "message": question})
        answer = f"{data['reply']}\n\n*{data['seconds']} s*"
        st.chat_message("assistant").write(answer)
        messages.extend([("user", question), ("assistant", answer)])


# ---------- 2. Dashboard ----------
def dashboard_page():
    st.header("Dashboard")
    data = api("/api/dashboard")

    cols = st.columns(5)
    cols[0].metric("Chats", data["chats"])
    cols[1].metric("Handled without ticket", data["solved"])
    cols[2].metric("Messages answered", data["messages"])
    cols[3].metric("Avg response (s)", data["avg_seconds"])
    cols[4].metric("Tickets", len(data["tickets"]))

    st.subheader("Tickets and their chats")
    if not data["tickets"]:
        st.info("No tickets yet.")

    for t in data["tickets"]:
        with st.expander(f"#{t['id']} {t['customer']}, {t['type']} ({t['status']})"):
            st.text(t["description"])
            st.text(t["chat"])


# ---------- 3. Policies ----------
def policies_page():
    st.header("Policy documents")
    query = st.text_input("Search the knowledge base", placeholder="For example: return window")
    data = api("/api/knowledge?q=" + quote(query))

    for name in data["files"]:
        st.link_button(name, f"{PUBLIC_API}/policies/{quote(name)}")
    st.caption(f"{data['total_chunks']} text passages in the knowledge base")

    for r in data["results"]:
        with st.container(border=True):
            st.caption(f"{r['source']}, page {r['page']}")
            st.text(r["text"])


# ---------- 4. Approvals ----------
def approvals_page():
    st.header("Human approval")

    if "token" not in st.session_state:
        with st.form("login"):
            email = st.text_input("Email", "manager@shopease.com")
            password = st.text_input("Password",type="password")
            if st.form_submit_button("Log in"):
                st.session_state.token = api("/api/login", {"email": email, "password": password})["token"]
                st.rerun()
        return

    tickets = api("/api/approvals")
    waiting = [t for t in tickets if t["status"] in ("open", "pending_approval")]
    approved = [t for t in tickets if t["status"] == "approved"]
    rejected = [t for t in tickets if t["status"] == "rejected"]
    decided = len(approved) + len(rejected)

    cols = st.columns(5)
    cols[0].metric("Waiting", len(waiting))
    cols[1].metric("Approved", len(approved))
    cols[2].metric("Rejected", len(rejected))
    cols[3].metric("Approved amount", f"₹{sum(t['amount'] for t in approved):,.0f}")
    cols[4].metric("Approval rate", f"{len(approved) / decided:.0%}" if decided else "n/a")

    st.subheader("Waiting for a decision")
    if not waiting:
        st.info("Nothing is waiting.")

    for t in waiting:
        with st.container(border=True):
            st.write(f"**#{t['id']} {t['customer']}, ₹{t['amount']:,.0f}**")
            st.text(t["description"])
            remarks = st.text_input("Reason (needed to reject)", key=f"r{t['id']}")
            left, right = st.columns(2)
            decision = None
            if left.button("Approve", key=f"a{t['id']}", type="primary"):
                decision = "approved"
            if right.button("Reject", key=f"x{t['id']}"):
                decision = "rejected"
            if decision:
                api(f"/api/approvals/{t['id']}", {"decision": decision, "remarks": remarks})
                st.rerun()

    st.subheader("Past decisions")
    if decided:
        st.dataframe(approved + rejected, hide_index=True)
    else:
        st.info("No decisions yet.")


pages = {"Chat": chat_page, "Dashboard": dashboard_page,
         "Policies": policies_page, "Approvals": approvals_page}
st.sidebar.title("ResolveAI")
pages[st.sidebar.radio("Section", list(pages))]()
