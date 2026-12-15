import sys
import sqlite3
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
RECEIPTS_DIR = DATA_DIR / "receipts"
EXPORTS_DIR = DATA_DIR / "exports"
DB_PATH = DATA_DIR / "shelflife.db"


def ensure_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    ensure_directories()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT DEFAULT 'Electronics',
            vendor TEXT,
            purchase_date TEXT NOT NULL,
            price REAL DEFAULT 0.0,
            currency TEXT DEFAULT 'INR',
            warranty_months INTEGER DEFAULT 12,
            warranty_expiry TEXT,
            return_deadline TEXT,
            serial_number TEXT,
            receipt_path TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_name TEXT NOT NULL,
            billing_cycle TEXT DEFAULT 'Monthly',
            amount REAL NOT NULL,
            currency TEXT DEFAULT 'INR',
            next_renewal_date TEXT NOT NULL,
            is_free_trial INTEGER DEFAULT 0,
            auto_renew INTEGER DEFAULT 1,
            status TEXT DEFAULT 'Active',
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def add_months(start_date: date, months: int) -> date:
    month = start_date.month - 1 + months
    year = start_date.year + month // 12
    month = month % 12 + 1
    day = min(
        start_date.day,
        [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
         31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]
    )
    return date(year, month, day)


def compute_status(target_date_str: Optional[str]) -> Dict[str, Any]:
    if not target_date_str:
        return {"status": "none", "days_left": None}
    try:
        target = datetime.strptime(target_date_str, "%Y-%m-%d").date()
        today = date.today()
        days_left = (target - today).days
        if days_left < 0:
            status = "expired"
        elif days_left <= 30:
            status = "expiring_soon"
        else:
            status = "active"
        return {"status": status, "days_left": days_left}
    except ValueError:
        return {"status": "none", "days_left": None}


def create_product(data: Dict[str, Any]) -> int:
    purchase_dt = datetime.strptime(data["purchase_date"], "%Y-%m-%d").date()
    warranty_months = int(data.get("warranty_months") or 0)

    warranty_expiry = data.get("warranty_expiry")
    if not warranty_expiry and warranty_months > 0:
        warranty_expiry = add_months(purchase_dt, warranty_months).strftime("%Y-%m-%d")

    return_deadline = data.get("return_deadline")
    if not return_deadline:
        return_deadline = (purchase_dt + timedelta(days=7)).strftime("%Y-%m-%d")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO products (
            name, category, vendor, purchase_date, price, currency,
            warranty_months, warranty_expiry, return_deadline,
            serial_number, receipt_path, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["name"],
        data.get("category", "Electronics"),
        data.get("vendor", ""),
        data["purchase_date"],
        float(data.get("price") or 0.0),
        data.get("currency", "INR"),
        warranty_months,
        warranty_expiry,
        return_deadline,
        data.get("serial_number", ""),
        data.get("receipt_path", ""),
        data.get("notes", "")
    ))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def list_products() -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM products ORDER BY warranty_expiry ASC, id DESC").fetchall()
    conn.close()
    items = []
    for row in rows:
        item = dict(row)
        w_info = compute_status(item["warranty_expiry"])
        r_info = compute_status(item["return_deadline"])
        item["warranty_status"] = w_info["status"]
        item["warranty_days_left"] = w_info["days_left"]
        item["return_status"] = r_info["status"]
        item["return_days_left"] = r_info["days_left"]
        items.append(item)
    return items


def get_product(product_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()
    if not row:
        return None
    item = dict(row)
    w_info = compute_status(item["warranty_expiry"])
    item["warranty_status"] = w_info["status"]
    item["warranty_days_left"] = w_info["days_left"]
    return item


def delete_product(product_id: int) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()


def create_subscription(data: Dict[str, Any]) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO subscriptions (
            service_name, billing_cycle, amount, currency,
            next_renewal_date, is_free_trial, auto_renew, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["service_name"],
        data.get("billing_cycle", "Monthly"),
        float(data["amount"]),
        data.get("currency", "INR"),
        data["next_renewal_date"],
        1 if data.get("is_free_trial") else 0,
        1 if data.get("auto_renew", True) else 0,
        data.get("notes", "")
    ))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def list_subscriptions() -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM subscriptions ORDER BY next_renewal_date ASC").fetchall()
    conn.close()
    subs = []
    for row in rows:
        item = dict(row)
        r_info = compute_status(item["next_renewal_date"])
        item["renewal_status"] = r_info["status"]
        item["days_left"] = r_info["days_left"]
        subs.append(item)
    return subs


def renew_subscription(sub_id: int) -> None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM subscriptions WHERE id = ?", (sub_id,)).fetchone()
    if row:
        current_dt = datetime.strptime(row["next_renewal_date"], "%Y-%m-%d").date()
        cycle = row["billing_cycle"]
        months = 12 if cycle == "Yearly" else (3 if cycle == "Quarterly" else 1)
        next_dt = add_months(current_dt, months).strftime("%Y-%m-%d")
        conn.execute(
            "UPDATE subscriptions SET next_renewal_date = ?, is_free_trial = 0 WHERE id = ?",
            (next_dt, sub_id)
        )
        conn.commit()
    conn.close()


def delete_subscription(sub_id: int) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM subscriptions WHERE id = ?", (sub_id,))
    conn.commit()
    conn.close()