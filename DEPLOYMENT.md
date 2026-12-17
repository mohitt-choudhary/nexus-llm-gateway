# NEXUS Production Deployment Guide

## Prerequisites
- Docker & Docker Compose
- PostgreSQL 16+
- Redis 7+

## 1. Environment Configuration
Copy `.env.example` to `.env` and set:
- `ENVIRONMENT=production`
- `DEBUG=false`
- `ADMIN_API_KEY` (strong random secret)
- `DATABASE_URL` and `REDIS_URL`
- Provider API keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY`)
- Optional OpenTelemetry: `OTEL_ENABLED=true`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318/v1/traces`

## 2. Database Migrations
Run Alembic migrations before starting traffic:
```bash
cd backend
alembic upgrade head
```

## 3. Running with Docker Compose
```bash
docker compose up -d --build
```

## 4. Observability
- **Health**: `GET /health`
- **Readiness**: `GET /ready`
- **Prometheus Metrics**: `GET /metrics` (set `METRICS_AUTH_REQUIRED=true` in production to require `X-Admin-Key`)
