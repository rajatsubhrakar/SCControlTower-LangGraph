from typing import TypedDict, Optional, Dict, Any, Literal

from langgraph.graph import StateGraph, END

from app.config import AGENT_API_KEY
from app.guardrails import mask_pii, detect_prompt_injection, classify_risk, validate_output
from app.audit import build_audit_event, write_audit_log
from app.compliance_rag import answer_compliance_question
from app.order_agent import check_inventory, create_order
from app.shipment_agent import plan_best_shipment
from app.hitl import create_human_approval_request


class RetailAgentState(TypedDict, total=False):
    user_id: str
    user_role: str
    jurisdiction: str
    user_request: str
    product_name: Optional[str]
    quantity: Optional[int]
    tax_rate: float
    target_currency: str
    origin_zip: str
    destination_zip: str
    service_level: str
    create_order_flag: bool
    safe_request: str
    risk: Dict[str, Any]
    status: str
    compliance_result: Dict[str, Any]
    inventory_result: Dict[str, Any]
    shipment_result: Dict[str, Any]
    order_result: Dict[str, Any]
    final_response: Dict[str, Any]


def guardrails_node(state: RetailAgentState) -> RetailAgentState:
    risk = classify_risk(state["user_request"])
    safe_request = mask_pii(state["user_request"])

    write_audit_log(
        build_audit_event(
            event_type="LANGGRAPH_REQUEST_RECEIVED",
            user_id=state["user_id"],
            user_role=state["user_role"],
            payload={"request": safe_request, "risk": risk}
        )
    )

    if detect_prompt_injection(state["user_request"]):
        return {
            **state,
            "risk": risk,
            "safe_request": safe_request,
            "status": "BLOCKED",
            "final_response": {
                "status": "BLOCKED",
                "message": "Request blocked due to unsafe instruction.",
                "risk": risk
            }
        }

    return {
        **state,
        "risk": risk,
        "safe_request": safe_request,
        "status": "GUARDRAILS_PASSED"
    }


def compliance_node(state: RetailAgentState) -> RetailAgentState:
    result = answer_compliance_question(
        question=state["safe_request"],
        user_role=state["user_role"],
        jurisdiction=state["jurisdiction"]
    )

    return {
        **state,
        "compliance_result": result,
        "status": "COMPLIANCE_COMPLETED"
    }


def inventory_node(state: RetailAgentState) -> RetailAgentState:
    if not state.get("product_name"):
        return {
            **state,
            "inventory_result": None,
            "status": "NO_INVENTORY_REQUIRED"
        }

    result = check_inventory(
        product_name=state["product_name"],
        api_key=AGENT_API_KEY
    )

    return {
        **state,
        "inventory_result": result,
        "status": "INVENTORY_COMPLETED"
    }


def shipment_node(state: RetailAgentState) -> RetailAgentState:
    if not state.get("product_name") or not state.get("quantity"):
        return {
            **state,
            "shipment_result": None,
            "status": "NO_SHIPMENT_REQUIRED"
        }

    result = plan_best_shipment(
        product_name=state["product_name"],
        quantity=state["quantity"],
        origin_zip=state.get("origin_zip", "75078"),
        destination_zip=state.get("destination_zip", "10001"),
        service_level=state.get("service_level", "EXPRESS"),
        api_key=AGENT_API_KEY
    )

    return {
        **state,
        "shipment_result": result,
        "status": "SHIPMENT_COMPLETED"
    }


def human_review_node(state: RetailAgentState) -> RetailAgentState:
    approval = create_human_approval_request(
        user_id=state["user_id"],
        user_role=state["user_role"],
        request_type="ORDER_COMPLIANCE_REVIEW",
        reason="Human approval required due to compliance risk or order execution.",
        payload={
            "user_request": state["safe_request"],
            "risk": state["risk"],
            "compliance_result": state.get("compliance_result"),
            "inventory_result": state.get("inventory_result"),
            "shipment_result": state.get("shipment_result"),
            "product_name": state.get("product_name"),
            "quantity": state.get("quantity"),
            "target_currency": state.get("target_currency"),
            "create_order_flag": state.get("create_order_flag")
        }
    )

    return {
        **state,
        "status": "PENDING_HUMAN_APPROVAL",
        "final_response": {
            "status": "PENDING_HUMAN_APPROVAL",
            "approval_id": approval["approval_id"],
            "reason": approval["reason"],
            "risk": state["risk"],
            "compliance_guidance": state.get("compliance_result"),
            "inventory": state.get("inventory_result"),
            "shipment": state.get("shipment_result"),
            "next_step": "Human reviewer must approve before execution."
        }
    }


def order_node(state: RetailAgentState) -> RetailAgentState:
    if not state.get("create_order_flag"):
        return {
            **state,
            "order_result": None,
            "status": "NO_ORDER_REQUIRED"
        }

    shipment_method = "UNKNOWN"

    if state.get("shipment_result"):
        shipment_method = state["shipment_result"].get("carrier", "UNKNOWN")

    result = create_order(
        user_role=state["user_role"],
        product_name=state["product_name"],
        quantity=state["quantity"],
        tax_rate=state.get("tax_rate", 8.25),
        target_currency=state.get("target_currency", "USD"),
        shipment_method=shipment_method,
        api_key=AGENT_API_KEY
    )

    return {
        **state,
        "order_result": result,
        "status": "ORDER_COMPLETED"
    }


def final_response_node(state: RetailAgentState) -> RetailAgentState:
    response = {
        "status": "COMPLETED",
        "risk": state.get("risk"),
        "compliance_guidance": state.get("compliance_result"),
        "inventory": state.get("inventory_result"),
        "shipment": state.get("shipment_result"),
        "order": state.get("order_result")
    }

    response["safe_summary"] = validate_output(str(response))

    write_audit_log(
        build_audit_event(
            event_type="LANGGRAPH_RESPONSE_SENT",
            user_id=state["user_id"],
            user_role=state["user_role"],
            payload=response
        )
    )

    return {
        **state,
        "final_response": response,
        "status": "COMPLETED"
    }


def route_after_guardrails(state: RetailAgentState) -> Literal["end", "compliance"]:
    if state.get("status") == "BLOCKED":
        return "end"
    return "compliance"


def route_after_shipment(state: RetailAgentState) -> Literal["human_review", "order", "final"]:
    risk = state.get("risk", {})
    compliance = state.get("compliance_result", {})

    human_review_required = (
        risk.get("risk_level") == "HIGH"
        or compliance.get("legal_review_required", False)
        or bool(state.get("create_order_flag"))
    )

    if human_review_required:
        return "human_review"

    if state.get("create_order_flag"):
        return "order"

    return "final"


def build_retail_enterprise_graph():
    graph = StateGraph(RetailAgentState)

    graph.add_node("guardrails", guardrails_node)
    graph.add_node("compliance", compliance_node)
    graph.add_node("inventory", inventory_node)
    graph.add_node("shipment", shipment_node)
    graph.add_node("human_review", human_review_node)
    graph.add_node("order", order_node)
    graph.add_node("final", final_response_node)

    graph.set_entry_point("guardrails")

    graph.add_conditional_edges(
        "guardrails",
        route_after_guardrails,
        {
            "end": END,
            "compliance": "compliance"
        }
    )

    graph.add_edge("compliance", "inventory")
    graph.add_edge("inventory", "shipment")

    graph.add_conditional_edges(
        "shipment",
        route_after_shipment,
        {
            "human_review": "human_review",
            "order": "order",
            "final": "final"
        }
    )

    graph.add_edge("human_review", END)
    graph.add_edge("order", "final")
    graph.add_edge("final", END)

    return graph.compile()


def run_langgraph_workflow(input_state: RetailAgentState) -> dict:
    app = build_retail_enterprise_graph()
    result = app.invoke(input_state)
    return result.get("final_response", result)
