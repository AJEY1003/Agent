from typing import List, Optional
from pydantic import BaseModel, Field

class ContactInfo(BaseModel):
    company_name: Optional[str] = None
    contact_name: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

class InvoiceLineItem(BaseModel):
    description: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    total: Optional[float] = None

class InvoiceSchema(BaseModel):
    invoice_id: Optional[str] = None
    vendor_name: Optional[str] = None
    vendor_address: Optional[str] = None
    vendor_phone: Optional[str] = None
    vendor_email: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    po_number: Optional[str] = None
    
    bill_to: Optional[ContactInfo] = None
    ship_to: Optional[ContactInfo] = None
    
    line_items: List[InvoiceLineItem] = Field(default_factory=list)
    
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    discount: Optional[float] = None
    total_amount: Optional[float] = None
    
    currency: Optional[str] = None
    payment_terms: Optional[str] = None
    notes: Optional[str] = None
