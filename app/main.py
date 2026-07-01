from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from app.config import AGENT_API_KEY
from app.database import setup_database
from app.langgraph_orchestrator import run_langgraph_workflow
from app.hitl import (
    list_pending_approvals,
    review_human_approval_request,
    ApprovalStatus
)


app = FastAPI(
    title="Retail Enterprise Agentic AI",
    version="1.0.0"
)


class EnterpriseAgentRequest(BaseModel):
    user_id: str
    user_role: str
    jurisdiction: str
    user_request: str
    product_name: Optional[str] = None
    quantity: Optional[int] = None
    tax_rate: float = 8.25
    target_currency: str = "USD"
    origin_zip: str = "75078"
    destination_zip: str = "10001"
    service_level: str = "EXPRESS"
    create_order_flag: bool = False


class ApprovalDecisionRequest(BaseModel):
    reviewer_id: str
    decision: str
    comments: Optional[str] = None


@app.on_event("startup")
def startup():
    setup_database()


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "retail-enterprise-agentic-ai"
    }


@app.post("/agent/run")
def run_agent(
    request: EnterpriseAgentRequest,
    x_api_key: str = Header(...)
):
    if x_api_key != AGENT_API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

    return run_langgraph_workflow({
        "user_id": request.user_id,
        "user_role": request.user_role,
        "jurisdiction": request.jurisdiction,
        "user_request": request.user_request,
        "product_name": request.product_name,
        "quantity": request.quantity,
        "tax_rate": request.tax_rate,
        "target_currency": request.target_currency,
        "origin_zip": request.origin_zip,
        "destination_zip": request.destination_zip,
        "service_level": request.service_level,
        "create_order_flag": request.create_order_flag
    })


@app.get("/approvals/pending")
def pending_approvals(x_api_key: str = Header(...)):
    if x_api_key != AGENT_API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

    return {
        "pending_approvals": list_pending_approvals()
    }


@app.post("/approvals/{approval_id}/review")
def review_approval(
    approval_id: str,
    request: ApprovalDecisionRequest,
    x_api_key: str = Header(...)
):
    if x_api_key != AGENT_API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

    decision = (
        ApprovalStatus.APPROVED
        if request.decision.upper() == "APPROVED"
        else ApprovalStatus.REJECTED
    )

    return review_human_approval_request(
        approval_id=approval_id,
        reviewer_id=request.reviewer_id,
        decision=decision,
        comments=request.comments
    )
