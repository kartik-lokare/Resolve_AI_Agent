<div align="center">

# 🤖 ResolveAI: AI Customer Support Agent

### A GenAI agent with RAG, tool calling and human approval, containerized and deployed to the cloud

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://resolveaiagent-ivryxexguzjrb456cwkqqc.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/kartik-lokare/Resolve_AI_Agent/actions)

**[🚀 Try the Live App](https://resolveaiagent-ivryxexguzjrb456cwkqqc.streamlit.app/)**

</div>

> ⏳ The backend runs on Render's free tier, so the first request after a quiet period can take about a minute.

---

## 🎯 Objective

Answer customer questions for **ShopEase**, a sample online store: explain company policies, check orders, raise tickets and record refund requests, with a **human manager** making the refund decision.

All customer and order data is sample data.

---

## ✨ Features

| Section | What it does |
| --- | --- |
| **Chat** | Ask about policies, orders, tickets and refunds |
| **Dashboard** | Chats, chats handled without a ticket, response time, tickets and their chats |
| **Policies** | Open policy PDFs and search the knowledge base |
| **Approvals** | Manager login, approve or reject refunds, approval statistics |

For the demo login, see the **Approvals** page.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U([👤 User]) --> F[Streamlit Frontend]
    F -->|REST API| B[FastAPI Backend]
    B --> A[LangGraph Agent]
    A <--> G[Gemini LLM]
    A --> T[Tools]
    T --> D[(MySQL / TiDB)]
    T --> R[Hybrid Search<br/>BM25 + Chroma]
    R --> P[Policy PDFs]
```

### Agent loop

```
START → agent ──(tool needed)──→ tools ──→ agent
          └──(no tool needed)──→ END
```

### Agent tools

| Tool | Purpose |
| --- | --- |
| `search_policy` | Finds policy passages (RAG) |
| `get_my_order` | Order, delivery and payment status |
| `create_ticket` | Raises a support ticket |
| `get_my_tickets` | Ticket status and manager decision |
| `request_refund` | Records a refund request (does not move money) |

### Design choices

- **Hybrid search:** BM25 matches exact words and vector search matches meaning (weights 0.2 and 0.8).
- **Injected `customer_id`:** the program supplies it, so the model cannot choose another customer's ID.
- **Human in the loop:** refunds above ₹5,000 are marked `pending_approval`. Smaller ones are marked `open`. A manager decides both.

### Database

| Table | Stores |
| --- | --- |
| `customers` | Customer details and their latest order |
| `tickets` | Support tickets, refund decisions and chat history |

---

## 🛠️ Tools and Technologies

| Category | Tools |
| --- | --- |
| **LLM and agent** | Gemini, LangChain, LangGraph |
| **RAG** | Chroma, BM25, Gemini embeddings, PyPDF |
| **Backend** | FastAPI, Uvicorn, SQLAlchemy |
| **Frontend** | Streamlit, Requests |
| **Database** | MySQL (local), TiDB Cloud (deployed) |
| **Testing and CI** | Pytest, GitHub Actions |
| **Deployment** | Docker, Docker Compose, Render, Streamlit Community Cloud |

---

## 📁 Project Structure

```
Resolve_AI_Agent/
├── .github/workflows/ci.yml
├── backend/
│   ├── app.py              # API routes
│   ├── agent.py            # LangGraph agent
│   ├── tools.py            # Agent tools
│   ├── RAG.py              # Policy search and LLM
│   ├── database.py         # Tables and connection
│   ├── setup_db.py         # Creates tables and sample data
│   ├── test_app.py
│   ├── company_policies/   # Policy PDFs
│   ├── chroma_db/          # Saved embeddings
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── frontend.py         # Streamlit UI
│   ├── test_frontend.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🚀 How to Run

You need Docker and a [Gemini API key](https://aistudio.google.com/).

```bash
git clone https://github.com/kartik-lokare/Resolve_AI_Agent.git
cd Resolve_AI_Agent
```

Copy `.env.example` to `.env` and set at least:

```
GOOGLE_API_KEY=
DB_PASSWORD=
MANAGER_EMAIL=
MANAGER_PASSWORD=
```

Then start everything:

```bash
docker compose up --build
```

| Service | URL |
| --- | --- |
| App | http://localhost:8501 |
| API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |

On a first run without saved embeddings, loading is slow because of the Gemini free-tier rate limit.

---

## 🔌 API

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/customers` | List sample customers |
| POST | `/api/chat` | Send a message to the agent |
| GET | `/api/dashboard` | Chat and ticket statistics |
| GET | `/api/knowledge?q=` | Search policies |
| POST | `/api/login` | Manager login |
| GET | `/api/approvals` | List refund requests (login required) |
| POST | `/api/approvals/{ticket_id}` | Approve or reject (login required) |

---

## ⚙️ CI/CD

| Job | What it does |
| --- | --- |
| `backend` | Runs backend tests and builds the Docker image |
| `frontend` | Runs frontend tests and builds the Docker image |

The tests use stand-ins for Gemini and the backend, so CI needs no API key. They check page loading, login and access control, not the quality of AI answers.

---

## ☁️ Deployment

| Part | Platform |
| --- | --- |
| Frontend | Streamlit Community Cloud (`API_URL` secret) |
| Backend | Render, Docker, root directory `backend` |
| Database | TiDB Cloud |

---

## 📸 Screenshots

![Chat](Screenshots/chat.png)
![Approvals](Screenshots/approvals.png)

---

## ⚠️ Limitations

- No customer login: the demo lets you pick any sample customer.
- The dashboard is open to everyone.
- One order per customer.
- Chat memory, manager sessions and response-time logs are lost on restart.

## 🔮 Future Work

- [ ] Evaluation set for retrieval, tool choice and response time
- [ ] Customer login and a protected dashboard
- [ ] Order cancellation tool
- [ ] Answer feedback (👍 / 👎)

---

## 👤 Author

**Kartik Lokare**

- 💼 LinkedIn: [linkedin.com/in/kartik-lokare](https://www.linkedin.com/in/kartik-lokare)
- 🐙 GitHub: [@kartik-lokare](https://github.com/kartik-lokare)
- 📧 Email: [kartiklokare8@gmail.com](mailto:kartiklokare8@gmail.com)
