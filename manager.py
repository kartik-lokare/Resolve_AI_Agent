from database import SessionLocal,Ticket

with SessionLocal() as db:
    tickets =db.query(Ticket).filter(Ticket.issue_type =="refund",
        Ticket.status.in_(["open","pending_approval"])).all()

    if not tickets:
        print("No refund requests waiting.")

    for ticket in tickets:
        print(f"\nTicket {ticket.ticket_id} | Customer {ticket.customer_id}")
        print(ticket.description)
        choice = input("approve (a),reject (r) or skip (Enter): ").strip().lower()
        if choice == "a":
            ticket.status ="approved"
        elif choice =="r":
            remarks =input("Reason for rejection: ").strip()
            if not remarks:
                print("A reason is required.Skipped.")
                continue
            ticket.status ="rejected"
            ticket.manager_remarks =remarks
        else:
            continue

        db.commit()
        print("Saved:",ticket.status)
