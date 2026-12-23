from sqlalchemy import inspect, text

from database import Base, engine, SessionLocal, Customer

Base.metadata.create_all(engine)

# Add the new column if the tickets table already existed
if "chat_history" not in [c["name"] for c in inspect(engine).get_columns("tickets")]:
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE tickets ADD COLUMN chat_history TEXT"))

# id, name, order number, product, order status, amount, payment status
CUSTOMERS = [
    (1, "Rahul", "ORD1001", "Smart Watch", "Delivered", 7999, "Paid"),
    (2, "Priya", "ORD1002", "Headphones", "Shipped", 1499, "Paid"),
    (3, "Amit", "ORD1003", "Laptop", "Delivered", 55999, "Paid"),
    (4, "Sneha", "ORD1004", "Backpack", "Delivered", 999, "Paid"),
    (5, "Vikram", "ORD1005", "Mobile Phone", "Processing", 18999, "Pending"),
    (6, "Neha", "ORD1006", "Mixer Grinder", "Shipped", 3499, "Paid"),
    (7, "Arjun", "ORD1007", "Office Chair", "Cancelled", 6499, "Paid"),
    (8, "Pooja", "ORD1008", "Shoes", "Delivered", 2299, "Paid"),
]

with SessionLocal() as db:
    for cid, name, order, product, status, amount, payment in CUSTOMERS:
        if not db.get(Customer, cid):
            db.add(Customer(customer_id=cid, name=name, email=f"{name.lower()}@example.com",
                            order_number=order, product_name=product,
                            order_status=status, amount=amount, payment_status=payment))
    db.commit()

print("Database is ready.")