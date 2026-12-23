import json
import os
import secrets
import time
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from agent import agent
from database import SessionLocal, Customer, Ticket
from RAG import hybrid_retriever, chunks

MANAGER_EMAIL = os.getenv("MANAGER_EMAIL", "manager@shopease.com")
MANAGER_PASSWORD = os.getenv("MANAGER_PASSWORD", "manager123")
LOG_FILE = Path("chat_log.jsonl")

app = FastAPI()
app.mount("/policies",StaticFiles(directory="company_policies"), name="policies")
sessions = {}
tokens = set()

class Chat(BaseModel):
    session_id: str
    customer_id: int
    message: str

class Login(BaseModel):
    email: str
    password: str

class Decision(BaseModel):
    decision: str
    remarks: str = ""

def check_login(token):
    if token not in tokens:
        raise HTTPException(401, "Please log in")


@app.get("/")
def home():
    return {"message": "ResolveAI backend is running"}


@app.get("/api/customers")
def customers():
    with SessionLocal() as db:
        return [{"id": c.customer_id, "name": c.name} for c in db.query(Customer).all()]


@app.post("/api/chat")
def chat(data:Chat):
    key =(data.session_id,data.customer_id)
    history = sessions.get(key, [])

    with SessionLocal() as db:
        old_ids = {t.ticket_id for t in db.query(Ticket).filter(Ticket.customer_id == data.customer_id)}

    start = time.time()
    result = agent.invoke({
        "messages": history + [HumanMessage(content=data.message)],
        "customer_id": data.customer_id
    })
    seconds = round(time.time() - start, 2)
    sessions[key] = result["messages"]
    reply = result["messages"][-1].text

    # Save the chat on any ticket created by this message
    transcript = "\n".join(
        f"{'Customer' if m.type == 'human' else 'AI'}: {m.text}"
        for m in result["messages"] if m.type in ("human", "ai") and m.text
    )
    with SessionLocal() as db:
        new = [t for t in db.query(Ticket).filter(Ticket.customer_id == data.customer_id)
               if t.ticket_id not in old_ids]
        for ticket in new:
            ticket.chat_history = transcript
        db.commit()

    with LOG_FILE.open("a") as f:
        f.write(json.dumps({"session": data.session_id, "seconds": seconds, "ticket": bool(new)}) + "\n")

    return {"reply": reply, "seconds": seconds}


@app.get("/api/dashboard")
def dashboard():
    logs = [json.loads(line) for line in LOG_FILE.read_text().splitlines()] if LOG_FILE.exists() else []
    chats = {row["session"] for row in logs}
    escalated = {row["session"] for row in logs if row["ticket"]}

    with SessionLocal() as db:
        rows = db.query(Ticket, Customer).join(Customer, Ticket.customer_id == Customer.customer_id) \
            .order_by(Ticket.ticket_id.desc()).all()
        tickets = [{"id": t.ticket_id, "customer": c.name, "type": t.issue_type,
                    "status": t.status, "description": t.description,
                    "chat": t.chat_history or "No chat saved"} for t, c in rows]

    return {
        "chats": len(chats),
        "solved": len(chats - escalated),
        "messages": len(logs),
        "avg_seconds": round(sum(r["seconds"] for r in logs) / len(logs), 2) if logs else 0,
        "tickets": tickets
    }


@app.get("/api/knowledge")
def knowledge(q: str = ""):
    files = sorted(p.name for p in Path("company_policies").glob("*.pdf"))
    found = hybrid_retriever.invoke(q) if q.strip() else []
    return {
        "files": files,
        "total_chunks": len(chunks),
        "results": [{"source": Path(d.metadata.get("source", "")).name,
                     "page": d.metadata.get("page", 0) + 1,
                     "text": d.page_content} for d in found[:5]]
    }


@app.post("/api/login")
def login(data: Login):
    email_ok = secrets.compare_digest(data.email.encode(), MANAGER_EMAIL.encode())
    password_ok = secrets.compare_digest(data.password.encode(), MANAGER_PASSWORD.encode())
    if not (email_ok and password_ok):
        raise HTTPException(401, "Wrong email or password")
    token = secrets.token_hex(16)
    tokens.add(token)
    return {"token": token}


@app.get("/api/approvals")
def approvals(token: str = Header("")):
    check_login(token)
    with SessionLocal() as db:
        rows = db.query(Ticket, Customer).join(Customer, Ticket.customer_id == Customer.customer_id) \
            .filter(Ticket.issue_type == "refund").order_by(Ticket.ticket_id.desc()).all()
        return [{"id": t.ticket_id, "customer": c.name, "amount": float(c.amount),
                 "status": t.status, "description": t.description,
                 "remarks": t.manager_remarks or ""} for t, c in rows]


@app.post("/api/approvals/{ticket_id}")
def decide(ticket_id: int, data: Decision, token: str = Header("")):
    check_login(token)
    if data.decision not in ("approved", "rejected"):
        raise HTTPException(400, "Invalid decision")
    if data.decision == "rejected" and not data.remarks.strip():
        raise HTTPException(400, "Write a reason to reject")

    with SessionLocal() as db:
        ticket = db.get(Ticket, ticket_id)
        if not ticket or ticket.issue_type != "refund" or ticket.status not in ("open", "pending_approval"):
            raise HTTPException(400, "This request is not waiting for a decision")
        ticket.status = data.decision
        ticket.manager_remarks = data.remarks.strip()
        db.commit()
    return {"ok": True}
