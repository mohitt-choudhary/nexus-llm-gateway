# NEXUS — Intelligent LLM Gateway

**Phase 1: Foundation and Architecture**

NEXUS is a centralized LLM gateway designed to provide a unified API across multiple LLM providers. Phase 1 establishes the backend API foundation, PostgreSQL + Alembic schema, structured logging, security primitives, and the dark-mode React dashboard shell.

## Architecture

- **Backend**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), PostgreSQL, Alembic, Redis (integration-ready).
- **Frontend**: React, TypeScript, Vite, Tailwind CSS, Lucide React.

## Quick Start

### 1. Environment
Copy `.env.example` to `.env` and update credentials as needed.

### 2. Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 3. Database Migrations
```bash
cd backend
alembic upgrade head
```

### 4. Frontend
```bash
cd frontend
npm install
npm run dev
```

### 5. Docker Compose
```bash
docker compose config
docker compose up --build
```
