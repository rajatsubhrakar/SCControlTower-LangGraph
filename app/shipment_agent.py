from app.config import AGENT_API_KEY
from app.database import get_db_connection


def require_auth(api_key: str):
    if api_key != AGENT_API_KEY:
        raise PermissionError("Unauthorized request")


def plan_best_shipment(
    product_name: str,
    quantity: int,
    origin_zip: str,
    destination_zip: str,
    service_level: str,
    api_key: str
) -> dict:
    require_auth(api_key)

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT weight_lbs FROM inventory WHERE LOWER(product_name) = LOWER(?)",
        (product_name,)
    )

    product = cursor.fetchone()

    if not product:
        conn.close()
        return {"status": "FAILED", "message": "Product not found"}

    total_weight = product["weight_lbs"] * quantity

    cursor.execute("""
        SELECT *
        FROM carrier_capacity
        WHERE origin_zip = ?
        AND destination_zip = ?
        AND UPPER(service_level) = UPPER(?)
        AND available_slots > 0
        ORDER BY base_cost ASC, eta_days ASC
        LIMIT 1
    """, (origin_zip, destination_zip, service_level))

    row = cursor.fetchone()
    conn.close()

    if not row:
        return {"status": "FAILED", "message": "No shipment available"}

    shipment_cost = row["base_cost"] + total_weight * 0.75

    return {
        "status": "PLANNED",
        "carrier": row["carrier"],
        "service_level": row["service_level"],
        "eta_days": row["eta_days"],
        "shipment_cost_usd": round(shipment_cost, 2),
        "total_weight_lbs": round(total_weight, 2)
    }
