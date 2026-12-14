from typing import Optional, Literal
from pydantic import BaseModel, Field


class ProductItemCreate(BaseModel):
    name: str
    category: str = "Electronics"
    vendor: Optional[str] = ""
    purchase_date: str  # YYYY-MM-DD
    price: float = 0.0
    currency: str = "INR"
    warranty_months: int = 12
    warranty_expiry: Optional[str] = None  # YYYY-MM-DD
    return_deadline: Optional[str] = None  # YYYY-MM-DD
    serial_number: Optional[str] = ""
    receipt_path: Optional[str] = ""
    notes: Optional[str] = ""


class SubscriptionCreate(BaseModel):
    service_name: str
    billing_cycle: Literal["Monthly", "Quarterly", "Yearly"] = "Monthly"
    amount: float
    currency: str = "INR"
    next_renewal_date: str  # YYYY-MM-DD
    is_free_trial: bool = False
    auto_renew: bool = True
    notes: Optional[str] = ""


class ExtractedReceiptSchema(BaseModel):
    """Structured output schema enforced on Gemini multimodal receipt parsing."""
    item_type: Literal["product", "subscription"] = Field(
        description="Whether this receipt is for a physical product or a recurring subscription."
    )
    name: str = Field(description="Main product or service name.")
    category: str = Field(
        description="Category such as Electronics, Appliance, Fashion, Home, Software, or Entertainment."
    )
    vendor: str = Field(description="Store, merchant, or brand name.")
    purchase_date: str = Field(description="Date of purchase in YYYY-MM-DD format.")
    price: float = Field(description="Total price paid as a numeric float.")
    currency: str = Field(default="INR", description="3-letter currency code like INR, USD, EUR.")
    warranty_months: int = Field(
        default=12,
        description="Warranty duration in months if mentioned, otherwise sensible default (12 for electronics, 0 for consumables)."
    )
    return_window_days: int = Field(
        default=7,
        description="Return or replacement window in days if stated on invoice, otherwise 7."
    )
    serial_number: str = Field(
        default="",
        description="Product serial number, IMEI, or model number if visible on receipt."
    )
    billing_cycle: Optional[Literal["Monthly", "Quarterly", "Yearly"]] = Field(
        default="Monthly",
        description="Only relevant if item_type is subscription."
    )
    is_free_trial: bool = Field(
        default=False,
        description="True if receipt mentions a free trial period."
    )