import os
from dotenv import load_dotenv

load_dotenv()

GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
GCP_LOCATION = os.getenv("GCP_LOCATION", "us-central1")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

BQ_DATASET_ID = os.getenv("BQ_DATASET_ID", "retail_ai_governance")
BQ_TABLE_ID = os.getenv("BQ_TABLE_ID", "enterprise_agent_audit_logs")

AGENT_API_KEY = os.getenv("AGENT_API_KEY", "demo-secure-key-123")
DB_NAME = os.getenv("DB_NAME", "retail_enterprise_agent.db")
