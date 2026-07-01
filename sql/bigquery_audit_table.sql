CREATE SCHEMA IF NOT EXISTS `PROJECT_ID.retail_ai_governance`;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.retail_ai_governance.enterprise_agent_audit_logs` (
  event_id STRING,
  event_type STRING,
  timestamp TIMESTAMP,
  user_id STRING,
  user_role STRING,
  payload STRING
);
