import json
import uuid
from datetime import datetime

from google.cloud import bigquery

from app.config import GCP_PROJECT_ID, BQ_DATASET_ID, BQ_TABLE_ID
from app.guardrails import mask_pii


def build_audit_event(event_type: str, user_id: str, user_role: str, payload: dict) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": user_id,
        "user_role": user_role,
        "payload": payload
    }


def write_audit_log(event: dict):
    safe_event = json.loads(json.dumps(event, default=str))
    safe_event["payload"] = {
        key: mask_pii(str(value))
        for key, value in safe_event.get("payload", {}).items()
    }

    if not GCP_PROJECT_ID:
        with open("enterprise_agent_audit_log.jsonl", "a") as file:
            file.write(json.dumps(safe_event) + "\n")
        return

    try:
        client = bigquery.Client(project=GCP_PROJECT_ID)
        table = f"{GCP_PROJECT_ID}.{BQ_DATASET_ID}.{BQ_TABLE_ID}"

        row = {
            "event_id": safe_event["event_id"],
            "event_type": safe_event["event_type"],
            "timestamp": safe_event["timestamp"],
            "user_id": safe_event["user_id"],
            "user_role": safe_event["user_role"],
            "payload": json.dumps(safe_event["payload"])
        }

        client.insert_rows_json(table, [row])

    except Exception:
        with open("enterprise_agent_audit_log.jsonl", "a") as file:
            file.write(json.dumps(safe_event) + "\n")
