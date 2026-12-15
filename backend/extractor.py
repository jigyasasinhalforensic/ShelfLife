import os
import uuid
import mimetypes
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types

from backend.database import BASE_DIR, RECEIPTS_DIR, ensure_directories
from backend.models import ExtractedReceiptSchema

load_dotenv(dotenv_path=BASE_DIR / ".env")

EXTRACTION_PROMPT = """
You are a precise receipt, invoice, and subscription bill parser for ShelfLife.
Analyze the attached receipt image or PDF document and extract the purchase details accurately.

Rules:
1. Determine if this is a physical 'product' or a recurring 'subscription'.
2. Extract the exact product/service name, merchant/vendor, purchase date (YYYY-MM-DD), total price paid, and 3-letter currency code (default to INR if ₹ or Rs is shown).
3. Look carefully for any mention of warranty duration (convert years to months, e.g., 1 year = 12) and return/replacement window in days (default to 7 if not explicitly stated).
4. Extract any visible Serial Number, IMEI, or Model Number into serial_number (leave empty string if none).
5. If it is a subscription or mentions a free trial, set item_type to 'subscription', detect billing_cycle ('Monthly', 'Quarterly', or 'Yearly'), and set is_free_trial to true if applicable.
"""


def save_uploaded_receipt(file_bytes: bytes, original_filename: str) -> Path:
    """Saves an uploaded receipt file into data/receipts/ with a unique safe filename."""
    ensure_directories()
    ext = Path(original_filename).suffix.lower() or ".jpg"
    safe_name = f"receipt_{uuid.uuid4().hex[:10]}{ext}"
    dest_path = RECEIPTS_DIR / safe_name
    dest_path.write_bytes(file_bytes)
    return dest_path


def get_mime_type(file_path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(str(file_path))
    if mime_type:
        return mime_type
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        return "application/pdf"
    if ext == ".webp":
        return "image/webp"
    if ext == ".png":
        return "image/png"
    return "image/jpeg"


def extract_receipt_data(file_path: Path, api_key: Optional[str] = None) -> Dict[str, Any]:
    """Sends a receipt image or PDF to Gemini and returns structured purchase fields."""
    load_dotenv(dotenv_path=BASE_DIR / ".env")
    key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    if not key or key == "your_google_gemini_api_key_here":
        raise ValueError(
            "Missing GEMINI_API_KEY. Add your free Gemini API key in Settings or inside your .env file."
        )

    client = genai.Client(api_key=key)
    file_bytes = file_path.read_bytes()
    mime_type = get_mime_type(file_path)

    contents = [
        types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
        EXTRACTION_PROMPT,
    ]

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=ExtractedReceiptSchema,
        temperature=0.1,
    )

    last_error = None
    for model_name in ("gemini-2.5-flash", "gemini-3.5-flash-lite"):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
            parsed = ExtractedReceiptSchema.model_validate_json(response.text)
            result = parsed.model_dump()
            result["receipt_path"] = str(file_path.relative_to(BASE_DIR))
            return result
        except Exception as exc:
            last_error = exc

    raise RuntimeError(f"Gemini receipt extraction failed: {last_error}")