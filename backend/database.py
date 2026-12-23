import certifi
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine,Column , Integer,String,Text,DECIMAL,TIMESTAMP,ForeignKey
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker,declarative_base
from sqlalchemy.sql import func

load_dotenv()

database_url = URL.create(drivername="mysql+pymysql",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST","localhost"),
    port=int(os.getenv("DB_PORT","3306")),
    database=os.getenv("DB_NAME","resolveAI")
)

connect_args = {}
if os.getenv("DB_SSL") == "true":
    connect_args = {"ssl": {"ca": certifi.where()}}

engine = create_engine(database_url, pool_pre_ping=True, connect_args=connect_args)
SessionLocal =sessionmaker(bind=engine)
Base= declarative_base()

class Customer(Base):
    __tablename__ = "customers"
    customer_id =Column(Integer,primary_key=True)
    name= Column(String(100),nullable=False)
    email = Column(String(150),unique=True,nullable=False)
    order_number = Column(String(50))
    product_name =Column(String(200))
    order_status= Column(String(50))
    amount =Column(DECIMAL(12,2))
    payment_status = Column(String(50))

class Ticket(Base):
    __tablename__ ="tickets"
    ticket_id =Column(Integer,primary_key=True)
    customer_id = Column(Integer,ForeignKey("customers.customer_id"),nullable=False)
    issue_type =Column(String(50),nullable=False)
    description = Column(Text)
    status = Column(String(30),default="open")
    manager_remarks =Column(Text)
    chat_history = Column(Text)
    created_at =Column(TIMESTAMP,server_default=func.current_timestamp())
