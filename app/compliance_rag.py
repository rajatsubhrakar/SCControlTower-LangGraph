import os
from google import genai
from google.genai.types import HttpOptions

from app.config import GCP_PROJECT_ID, GCP_LOCATION, GEMINI_MODEL
from app.policy_registry import POLICIES, is_policy_active
from app.guardrails import mask_pii, classify_risk
from app.rbac import can_view_policy


def get_gemini_client():
    if not GCP_PROJECT_ID:
        return None

    return genai.Client(
        vertexai=True,
        project=GCP_PROJECT_ID,
        location=GCP_LOCATION,
        http_options=HttpOptions(api_version="v1")
    )


def retrieve_policy_context(question: str, user_role: str, jurisdiction: str) -> tuple[str, list]:
    contexts = []
    sources = []

    for policy in POLICIES:
        if not is_policy_active(policy):
            continue

        if not can_view_policy(user_role, policy.approval_status):
            continue

        if policy.jurisdiction != jurisdiction:
            continue

        if not os.path.exists(policy.document_path):
            continue

        with open(policy.document_path, "r", encoding="utf-8") as f:
            content = f.read()

        contexts.append(
            f"""
Policy ID: {policy.policy_id}
Title: {policy.title}
Version: {policy.version}
Owner: {policy.compliance_owner}
Jurisdiction: {policy.jurisdiction}
Effective Date: {policy.effective_date}
Expiry Date: {policy.expiry_date}

Content:
{content}
"""
        )

        sources.append(policy.document_path)

    return "\n\n".join(contexts), sources


def answer_compliance_question(question: str, user_role: str, jurisdiction: str) -> dict:
    safe_question = mask_pii(question)
    risk = classify_risk(safe_question)

    context, sources = retrieve_policy_context(safe_question, user_role, jurisdiction)

    if not context:
        return {
            "answer": "I do not have enough approved compliance guidance available.",
            "risk": risk,
            "sources": [],
            "legal_review_required": True
        }

    prompt = f"""
You are a Retail Compliance Guidance AI Agent.

Rules:
- Answer only using approved policy context.
- Do not invent laws or requirements.
- Do not provide final legal advice.
- Include policy ID, version, owner, jurisdiction, and source.

Context:
{context}

Question:
{safe_question}
"""

    client = get_gemini_client()

    if client:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt
        )
        answer = response.text
    else:
        answer = f"Compliance guidance based on approved context:\n\n{context}"

    return {
        "answer": mask_pii(answer),
        "risk": risk,
        "sources": sources,
        "legal_review_required": risk["risk_level"] == "HIGH"
    }
