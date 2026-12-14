import os
import subprocess
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv, set_key
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.database import (
    BASE_DIR,
    DATA_DIR,
    init_db,
    create_product,
    list_products,
    get_product,
    delete_product,
    create_subscription,
    list_subscriptions,
    renew_subscription,
    delete_subscription,
)
from backend.models import ProductItemCreate, SubscriptionCreate
from backend.extractor import save_uploaded_receipt, extract_receipt_data
from backend.exporter import generate_warranty_claim_pdf, export_all_to_csv
from backend.notifier import get_urgent_alerts

load_dotenv()

FRONTEND_DIR = BASE_DIR / "frontend"
ENV_PATH = BASE_DIR / ".env"

app = FastAPI(title="ShelfLife API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ApiKeyUpdate(BaseModel):
    api_key: str


@app.on_event("startup")
def startup_event() -> None:
    init_db()
    FRONTEND_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/api/dashboard")
def get_dashboard_data():
    products = list_products()
    subscriptions = list_subscriptions()
    alerts = get_urgent_alerts(within_days=7)

    total_product_value = sum(float(p.get("price") or 0) for p in products)
    expiring_products = sum(
        1 for p in products if p.get("warranty_status") == "expiring_soon"
    )
    expiring_subs = sum(
        1 for s in subscriptions if s.get("renewal_status") == "expiring_soon"
    )

    monthly_sub_spend = 0.0
    for s in subscriptions:
        amt = float(s.get("amount") or 0)
        cycle = s.get("billing_cycle", "Monthly")
        if cycle == "Monthly":
            monthly_sub_spend += amt
        elif cycle == "Quarterly":
            monthly_sub_spend += amt / 3.0
        elif cycle == "Yearly":
            monthly_sub_spend += amt / 12.0

    current_key = os.getenv("GEMINI_API_KEY", "").strip()
    has_api_key = bool(current_key and current_key != "your_google_gemini_api_key_here")

    return {
        "products": products,
        "subscriptions": subscriptions,
        "alerts": alerts,
        "stats": {
            "total_products": len(products),
            "total_product_value": round(total_product_value, 2),
            "expiring_soon_count": expiring_products + expiring_subs,
            "monthly_sub_spend": round(monthly_sub_spend, 2),
        },
        "has_api_key": has_api_key,
    }


@app.post("/api/settings/api-key")
def update_api_key(payload: ApiKeyUpdate):
    clean_key = payload.api_key.strip()
    if not clean_key:
        raise HTTPException(status_code=400, detail="API key cannot be empty.")
    if not ENV_PATH.exists():
        ENV_PATH.write_text("", encoding="utf-8")
    set_key(str(ENV_PATH), "GEMINI_API_KEY", clean_key)
    os.environ["GEMINI_API_KEY"] = clean_key
    return {"status": "saved"}


@app.post("/api/receipts/scan")
async def scan_receipt(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided.")
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    saved_path = save_uploaded_receipt(file_bytes, file.filename)
    try:
        extracted = extract_receipt_data(saved_path)
        return {"status": "success", "data": extracted}
    except Exception as exc:
        rel_path = str(saved_path.relative_to(BASE_DIR))
        return {
            "status": "partial",
            "error": str(exc),
            "data": {"receipt_path": rel_path},
        }


@app.post("/api/products")
def add_product(item: ProductItemCreate):
    new_id = create_product(item.model_dump())
    return {"status": "created", "id": new_id}


@app.delete("/api/products/{product_id}")
def remove_product(product_id: int):
    delete_product(product_id)
    return {"status": "deleted"}


@app.post("/api/products/{product_id}/claim-pdf")
def create_claim_pdf(product_id: int):
    product = get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    pdf_path = generate_warranty_claim_pdf(product)
    open_in_windows(pdf_path)
    return {"status": "generated", "path": str(pdf_path)}


@app.get("/api/receipts/open/{product_id}")
def open_saved_receipt(product_id: int):
    product = get_product(product_id)
    if not product or not product.get("receipt_path"):
        raise HTTPException(status_code=404, detail="No receipt attached to this item.")
    full_path = BASE_DIR / product["receipt_path"]
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Receipt file missing from disk.")
    open_in_windows(full_path)
    return {"status": "opened", "path": str(full_path)}


@app.post("/api/subscriptions")
def add_subscription(sub: SubscriptionCreate):
    new_id = create_subscription(sub.model_dump())
    return {"status": "created", "id": new_id}


@app.post("/api/subscriptions/{sub_id}/renew")
def mark_subscription_renewed(sub_id: int):
    renew_subscription(sub_id)
    return {"status": "renewed"}


@app.delete("/api/subscriptions/{sub_id}")
def remove_subscription(sub_id: int):
    delete_subscription(sub_id)
    return {"status": "deleted"}


@app.post("/api/export/csv")
def export_csv():
    csv_path = export_all_to_csv(list_products(), list_subscriptions())
    open_in_windows(csv_path.parent)
    return {"status": "exported", "path": str(csv_path)}


def open_in_windows(target: Path) -> None:
    """Opens a generated PDF, receipt, or folder directly in Windows."""
    try:
        os.startfile(str(target))
    except Exception:
        try:
            subprocess.Popen(["explorer", str(target)])
        except Exception:
            pass


# Serve frontend static files
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index():
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        return {"message": "ShelfLife API running. Frontend files pending in Batch 4."}
    return FileResponse(str(index_file))