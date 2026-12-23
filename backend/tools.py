from typing import Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from database import SessionLocal, Customer, Ticket
from RAG import hybrid_retriever

CustomerId = Annotated[int,InjectedState("customer_id")]

def save_ticket(db,customer_id,issue_type,description ,status="open"):
    ticket = Ticket(customer_id=customer_id,issue_type=issue_type,description=description
                    ,status=status)
    db.add(ticket)
    db.commit()
    return ticket

@tool
def search_policy(question: str):
    """Search ShopEase policies (returns,refunds,delivery,warranty,etc.)."""
    documents = hybrid_retriever.invoke(question)
    return "\n\n".join(doc.page_content for doc in documents)

@tool
def get_my_order(customer_id: CustomerId):
    """Get the customer's order: product, delivery status, amount and payment status."""
    with SessionLocal() as db:
        customer = db.get(Customer,customer_id)

        if not customer or not customer.order_number:
            return "No order found for your account."
        return {"order_number": customer.order_number,
            "product": customer.product_name,
            "order_status": customer.order_status,
            "amount": str(customer.amount),
            "payment_status": customer.payment_status}


@tool
def create_ticket(issue_type:str ,description:str, customer_id:CustomerId):
    """Create a support ticket for a problem that needs a human. Not for refunds."""

    if issue_type.strip().lower() =="refund":
        return "Use the request_refund tool for refunds."
    with SessionLocal() as db:
        ticket = save_ticket(db, customer_id, issue_type, description)
        return {"ticket_id": ticket.ticket_id, "status": ticket.status}

@tool
def get_my_tickets(customer_id: CustomerId):
    """Get the customer's tickets, including refund approval or rejection."""
    with SessionLocal() as db:
        tickets = db.query(Ticket).filter(Ticket.customer_id == customer_id).all()

        if not tickets:
            return "You have no support tickets."

        return [
            {
                "ticket_id": t.ticket_id,
                "issue_type": t.issue_type,
                "description": t.description,
                "status": t.status,
                "manager_remarks": t.manager_remarks
            }
            for t in tickets
        ]

@tool
def request_refund(reason: str, customer_id: CustomerId):
    """Record a refund request for the customer's order. It does not send any money."""
    with SessionLocal() as db:
        customer = db.get(Customer, customer_id)

        if not customer or not customer.order_number:
            return "No order found for your account."

        if customer.payment_status != "Paid":
            return "This order is not marked as Paid, so a refund cannot be requested."

        # Stop duplicate refund requests
        old = db.query(Ticket).filter(
            Ticket.customer_id == customer_id,
            Ticket.issue_type == "refund",
            Ticket.status != "rejected"
        ).first()

        if old:
            return f"Refund ticket {old.ticket_id} already exists with status: {old.status}."

        status = "pending_approval" if customer.amount > 5000 else "open"

        ticket = save_ticket(
            db, customer_id, "refund",
            f"Refund of INR {customer.amount} for {customer.order_number}. Reason: {reason}",
            status
        )

        return {
            "ticket_id": ticket.ticket_id,
            "status": ticket.status,
            "note": "Request recorded. No money has been refunded yet."
        }


tools = [search_policy, get_my_order, create_ticket, get_my_tickets, request_refund]
