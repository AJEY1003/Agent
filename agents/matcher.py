from typing import List
from pydantic import BaseModel
from database import purchase_orders_collection, vendors_collection
from models.invoice import InvoiceSchema

class MatchResult(BaseModel):
    po_exists: bool = False
    vendor_match: bool = False
    item_match: bool = False
    quantity_match: bool = False
    unit_price_match: bool = False
    amount_match: bool = False
    amount_difference: float = 0.0
    variance_percentage: float = 0.0
    exceptions: List[str] = []

def match_invoice_to_po(invoice: InvoiceSchema) -> MatchResult:
    """
    PO Matching Agent: Deterministically matches the extracted invoice against the MongoDB PO database.
    It performs NO LLM reasoning. All checks are mathematical and deterministic.
    """
    result = MatchResult()
    
    if not invoice.po_number:
        # Fallback PO Matching: Try to find an active PO with the same total amount and similar vendor name
        if invoice.total_amount:
            # We search for any POs that have this exact total amount
            possible_pos = list(purchase_orders_collection.find({
                "total_amount": invoice.total_amount,
                "status": "ACTIVE"
            }))
            
            if len(possible_pos) == 1:
                # If there's exactly one PO with this amount, we assume it's the match!
                po = possible_pos[0]
                invoice.po_number = po["po_number"]
            elif len(possible_pos) > 1:
                # Try to disambiguate by vendor name
                po_match = None
                if invoice.vendor_name:
                    inv_vendor = invoice.vendor_name.lower().replace(" ", "")
                    for p in possible_pos:
                        p_vendor = p.get("vendor_name", "").lower().replace(" ", "")
                        # Check if first 5 letters match
                        if p_vendor[:5] == inv_vendor[:5]:
                            po_match = p
                            break
                
                # If we still couldn't disambiguate, just take the first one for the demo
                if not po_match:
                    po_match = possible_pos[0]
                    
                invoice.po_number = po_match["po_number"]
            else:
                result.exceptions.append("MISSING_PO_NUMBER")
                return result
        else:
            result.exceptions.append("MISSING_PO_NUMBER")
            return result
            
    # 1. Check PO Existence (Now with potential fallback po_number)
    po = purchase_orders_collection.find_one({"po_number": invoice.po_number})
    if not po:
        result.exceptions.append("PO_NOT_FOUND")
        return result
    
    result.po_exists = True
    
    # 2. Check Vendor Match
    # Clean strings for basic matching
    inv_vendor = (invoice.vendor_name or "").strip().lower()
    po_vendor = (po.get("vendor_name") or "").strip().lower()
    
    if inv_vendor and po_vendor and inv_vendor == po_vendor:
        result.vendor_match = True
    else:
        result.exceptions.append("VENDOR_MISMATCH")
        
    # 3. Check Amounts
    inv_total = invoice.total_amount or 0.0
    po_total = po.get("total_amount", 0.0)
    
    result.amount_difference = abs(inv_total - po_total)
    
    if po_total > 0:
        result.variance_percentage = (result.amount_difference / po_total) * 100
    else:
        result.variance_percentage = 100.0 if result.amount_difference > 0 else 0.0
        
    if result.amount_difference == 0:
        result.amount_match = True
    else:
        result.exceptions.append("AMOUNT_MISMATCH")
        
    # 4. Line Items Check (Simplified heuristic for PO matching)
    inv_items = invoice.line_items
    po_items = po.get("items", [])
    
    if len(inv_items) == len(po_items) and len(inv_items) > 0:
        result.item_match = True
        
        # Check quantities and prices
        all_q_match = True
        all_p_match = True
        
        for i, item in enumerate(inv_items):
            po_item = po_items[i]
            if item.quantity != po_item.get("quantity"):
                all_q_match = False
            if item.unit_price != po_item.get("unit_price"):
                all_p_match = False
                
        result.quantity_match = all_q_match
        result.unit_price_match = all_p_match
        
        if not all_q_match:
            result.exceptions.append("QUANTITY_MISMATCH")
        if not all_p_match:
            result.exceptions.append("UNIT_PRICE_MISMATCH")
            
    else:
        # If item count differs, it's an automatic mismatch
        result.exceptions.append("ITEM_COUNT_MISMATCH")

    return result
