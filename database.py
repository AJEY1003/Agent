import os
from datetime import datetime, timezone
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field
from pymongo import MongoClient
from dotenv import load_dotenv
import certifi

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
mongo_client = MongoClient(MONGODB_URI, tlsCAFile=certifi.where())
db = mongo_client.get_database("multiagent_invoice_system")

class LineItem(BaseModel):
    description: str
    quantity: float
    unit_price: float
    total: float

class PurchaseOrder(BaseModel):
    po_number: str
    vendor_id: str
    vendor_name: str
    items: List[LineItem] = []
    subtotal: float
    tax: float
    total_amount: float
    status: str = "ACTIVE" # ACTIVE, CLOSED, FULFILLED

class Vendor(BaseModel):
    vendor_id: str
    vendor_name: str
    status: str = "ACTIVE" # ACTIVE, BLOCKED

class ExpensePolicy(BaseModel):
    policy_name: str
    policy_type: str
    policy_value: Any
    description: str

class Invoice(BaseModel):
    invoice_id: str
    raw_input: str
    input_type: str = "TEXT" # TEXT, PDF, IMAGE
    extracted_data: Optional[Dict[str, Any]] = None
    processing_status: str = "PENDING"
    decision: Optional[str] = None
    risk_level: Optional[str] = None
    exceptions: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Database Collections
purchase_orders_collection = db.get_collection("purchase_orders")
vendors_collection = db.get_collection("vendors")
policies_collection = db.get_collection("expense_policies")
invoices_collection = db.get_collection("invoices")
