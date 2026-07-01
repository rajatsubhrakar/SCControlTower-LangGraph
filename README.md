# Retail Enterprise LangGraph Agentic AI Application

This is a consolidated Python project deployable on Google Cloud Run and usable in a Vertex AI/Gemini enterprise architecture.

## Capabilities

- LangGraph state-machine orchestration
- Retail Compliance RAG-style guidance
- Retail order agent
- Shipment planner agent
- Human-in-the-loop approval
- Prompt injection detection
- PII masking
- RBAC
- BigQuery audit logging
- Vertex AI Gemini support
- FastAPI REST endpoints
- Docker and Cloud Build deployment files

## Local Run

```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8080
```

## Test

```bash
curl -X POST "http://localhost:8080/agent/run" \
  -H "Content-Type: application/json" \
  -H "x-api-key: demo-secure-key-123" \
  -d @tests/sample_request.json
```

## Deploy

```bash
bash deployment/deploy_commands.sh
```

## Production Recommendations

- Replace SQLite with Cloud SQL or AlloyDB.
- Replace local policy lookup with Vertex AI Vector Search.
- Store secrets in Secret Manager.
- Protect Cloud Run with IAM or Apigee.
- Send audit logs to BigQuery.
