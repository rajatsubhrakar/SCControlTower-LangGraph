import requests
from app.config import AGENT_API_KEY
from app.database import get_db_connection
from app.rbac import can_create_order

FX_API_URL = "https://api.frankfurter.dev/v2/rates"


def require_auth(api_key: str):
    if api_key != AGENT_API_KEY:
        raise PermissionError("Unauthorized request")


def get_currency_rate(from_currency: str, to_currency: str, api_key: str) -> float:
    require_auth(api_key)

    if from_currency == to_currency:
        return 1.0

    response = requests.get(
        FX_API_URL,
        params={"base": from_currency, "quotes": to_currency},
        timeout=10
    )

    response.raise_for_status()
    return float(response.json()["rates"][to_currency])


def check_inventory(product_name: str, api_key: str) -> dict:
    require_auth(api_key)

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM inventory WHERE LOWER(product_name) = LOWER(?)",
        (product_name,)
    )

    row = cursor.fetchone()
    conn.close()

    if not row:
        return {"available": False, "message": "Product not found"}

    return {
        "available": row["stock"] > 0,
        "product_name": row["product_name"],
        "stock": row["stock"],
        "unit_price": row["unit_price"],
        "currency": row["currency"],
        "weight_lbs": row["weight_lbs"]
    }


def create_order(
    user_role: str,
    product_name: str,
    quantity: int,
    tax_rate: float,
    target_currency: str,
    shipment_method: str,
    api_key: str
) -> dict:
    require_auth(api_key)

    if not can_create_order(user_role):
        return {
            "status": "DENIED",
            "message": "User role is not authorized to create orders."
        }

    inventory = check_inventory(product_name, api_key)

    if not inventory["available"]:
        return {
            "status": "FAILED",
            "message": inventory["message"]
        }

    if quantity > inventory["stock"]:
        return {
            "status": "FAILED",
            "message": "Insufficient stock"
        }

    subtotal = quantity * inventory["unit_price"]
    tax = subtotal * tax_rate / 100
    total = subtotal + tax

    rate = get_currency_rate(
        inventory["currency"],
        target_currency,
        api_key
    )

    final_total = total * rate

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO orders
        (product_name, quantity, total_amount, currency, shipment_method, status)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        product_name,
        quantity,
        final_total,
        target_currency,
        shipment_method,
        "CONFIRMED"
    ))

    cursor.execute(
        "UPDATE inventory SET stock = stock - ? WHERE product_name = ?",
        (quantity, product_name)
    )

    conn.commit()
    order_id = cursor.lastrowid
    conn.close()

    return {
        "status": "CONFIRMED",
        "order_id": order_id,
        "product_name": product_name,
        "quantity": quantity,
        "total_amount": round(final_total, 2),
        "currency": target_currency,
        "shipment_method": shipment_method
    }
