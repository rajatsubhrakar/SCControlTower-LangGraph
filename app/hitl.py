import uuid
from enum import Enum
from datetime import datetime
from typing import Optional


class ApprovalStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


HITL_APPROVAL_STORE = {}


def create_human_approval_request(
    user_id: str,
    user_role: str,
    request_type: str,
    reason: str,
    payload: dict
) -> dict:
    approval_id = str(uuid.uuid4())

    approval = {
        "approval_id": approval_id,
        "status": ApprovalStatus.PENDING,
        "request_type": request_type,
        "reason": reason,
        "user_id": user_id,
        "user_role": user_role,
        "payload": payload,
        "created_at": datetime.utcnow().isoformat(),
        "reviewed_by": None,
        "reviewed_at": None,
        "review_comments": None
    }

    HITL_APPROVAL_STORE[approval_id] = approval
    return approval


def review_human_approval_request(
    approval_id: str,
    reviewer_id: str,
    decision: ApprovalStatus,
    comments: Optional[str] = None
) -> dict:
    approval = HITL_APPROVAL_STORE.get(approval_id)

    if not approval:
        return {"error": "Approval request not found"}

    approval["status"] = decision
    approval["reviewed_by"] = reviewer_id
    approval["reviewed_at"] = datetime.utcnow().isoformat()
    approval["review_comments"] = comments

    return approval


def get_approval_request(approval_id: str) -> dict:
    return HITL_APPROVAL_STORE.get(
        approval_id,
        {"error": "Approval request not found"}
    )


def list_pending_approvals() -> list:
    return [
        approval for approval in HITL_APPROVAL_STORE.values()
        if approval["status"] == ApprovalStatus.PENDING
    ]
