
Test app
 · PY
import os
import sys
from unittest.mock import MagicMock
 
# Test settings, so no real .env, database or API key is needed
os.environ.update(DB_PORT="3306", DB_HOST="localhost", DB_USER="test", DB_PASSWORD="test",
                  DB_NAME="test", DB_SSL="false",
                  MANAGER_EMAIL="test@example.com", MANAGER_PASSWORD="test-password")
sys.modules["RAG"] = MagicMock()  # fake AI model and policy search
 
from fastapi.testclient import TestClient
from app import app
 
client = TestClient(app)
 
 
def test_home():
    assert client.get("/").status_code == 200
 
 
def test_login():
    good = {"email": "test@example.com", "password": "test-password"}
    bad = {"email": "test@example.com", "password": "wrong"}
    assert client.post("/api/login", json=good).status_code == 200
    assert client.post("/api/login", json=bad).status_code == 401
 
 
def test_approvals_need_login():
    assert client.get("/api/approvals").status_code == 401