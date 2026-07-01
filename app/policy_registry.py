from datetime import datetime
from pydantic import BaseModel


class PolicyMetadata(BaseModel):
    policy_id: str
    title: str
    version: str
    document_path: str
    approval_status: str
    compliance_owner: str
    jurisdiction: str
    effective_date: str
    expiry_date: str


POLICIES = [
    PolicyMetadata(
        policy_id="RET-RETURN-CA",
        title="California Retail Return Policy",
        version="1.0.0",
        document_path="app/data/return_policy_ca.txt",
        approval_status="APPROVED",
        compliance_owner="Retail Compliance Team",
        jurisdiction="CA",
        effective_date="2026-01-01",
        expiry_date="2026-12-31"
    ),
    PolicyMetadata(
        policy_id="RET-PRIVACY-CA",
        title="California Customer Privacy Policy",
        version="1.0.0",
        document_path="app/data/privacy_policy_ca.txt",
        approval_status="APPROVED",
        compliance_owner="Privacy Office",
        jurisdiction="CA",
        effective_date="2026-01-01",
        expiry_date="2026-12-31"
    ),
    PolicyMetadata(
        policy_id="RET-LABOR-TX",
        title="Texas Retail Labor Policy",
        version="0.9.0",
        document_path="app/data/labor_policy_tx.txt",
        approval_status="PENDING_LEGAL_REVIEW",
        compliance_owner="HR Compliance",
        jurisdiction="TX",
        effective_date="2026-01-01",
        expiry_date="2026-12-31"
    )
]


def is_policy_active(policy: PolicyMetadata) -> bool:
    today = datetime.utcnow().date()
    effective = datetime.fromisoformat(policy.effective_date).date()
    expiry = datetime.fromisoformat(policy.expiry_date).date()

    return (
        policy.approval_status == "APPROVED"
        and effective <= today <= expiry
    )
