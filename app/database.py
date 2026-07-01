import sqlite3
from app.config import DB_NAME


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def setup_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            product_name TEXT PRIMARY KEY,
            stock INTEGER,
            unit_price REAL,
            currency TEXT,
            weight_lbs REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT,
            quantity INTEGER,
            total_amount REAL,
            currency TEXT,
            shipment_method TEXT,
            status TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS carrier_capacity (
            carrier TEXT,
            origin_zip TEXT,
            destination_zip TEXT,
            service_level TEXT,
            available_slots INTEGER,
            base_cost REAL,
            eta_days INTEGER
        )
    """)

    products = [
        ("laptop", 25, 1200.00, "USD", 4.5),
        ("keyboard", 100, 75.00, "USD", 2.0),
        ("mouse", 150, 25.00, "USD", 0.5),
        ("monitor", 40, 300.00, "USD", 12.0)
    ]

    carriers = [
        ("UPS", "75078", "10001", "EXPRESS", 5, 45.00, 2),
        ("FedEx", "75078", "10001", "EXPRESS", 8, 48.00, 2),
        ("UPS", "75078", "10001", "GROUND", 15, 18.50, 5)
    ]

    cursor.executemany(
        "INSERT OR IGNORE INTO inventory VALUES (?, ?, ?, ?, ?)",
        products
    )

    cursor.execute("DELETE FROM carrier_capacity")

    cursor.executemany(
        "INSERT INTO carrier_capacity VALUES (?, ?, ?, ?, ?, ?, ?)",
        carriers
    )

    conn.commit()
    conn.close()
