FROM python:3.12-slim

WORKDIR /app

# Install packages first, so rebuilds are faster
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Starts the backend. Render provides PORT; locally it is 8000
CMD ["sh", "-c", "python setup_db.py && uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}"]