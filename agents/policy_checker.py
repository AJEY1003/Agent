from typing import List
from pydantic import BaseModel
from database import policies_collection, vendors_collection, purchase_orders_collection
from models.invoice import InvoiceSchema
from agents.matcher import MatchResult

class PolicyResult(BaseModel):
    policy_passed: bool = True
    violations: List[str] = []

def validate_policies(invoice: InvoiceSchema, match_result: MatchResult) -> PolicyResult:
    """
    Policy Validation Agent: Validates the invoice against MongoDB expense policies.
    """
    result = PolicyResult()
    
    # Fetch all active policies from DB
    policies = list(policies_collection.find({}))
    
    # 1. PO_REQUIRED
    po_req_policy = next((p for p in policies if p["policy_type"] == "PO_REQUIRED"), None)
    if po_req_policy and po_req_policy.get("policy_value") is True:
        if not match_result.po_exists:
            result.violations.append("PO_REQUIRED_VIOLATION")
            
    # 2. MAX_PO_VARIANCE
    variance_policy = next((p for p in policies if p["policy_type"] == "MAX_PO_VARIANCE"), None)
    if variance_policy and match_result.po_exists:
        max_variance = float(variance_policy.get("policy_value", 0))
        if match_result.variance_percentage > max_variance:
            result.violations.append("AMOUNT_VARIANCE_EXCEEDED")
            
    # 3. APPROVAL_THRESHOLD
    threshold_policy = next((p for p in policies if p["policy_type"] == "APPROVAL_THRESHOLD"), None)
    if threshold_policy:
        threshold = float(threshold_policy.get("policy_value", 0))
        inv_total = invoice.total_amount or 0.0
        if inv_total > threshold:
            result.violations.append("APPROVAL_THRESHOLD_EXCEEDED")
            
    # 4. REQUIRED_INVOICE_FIELDS
    req_fields_policy = next((p for p in policies if p["policy_type"] == "REQUIRED_INVOICE_FIELDS"), None)
    if req_fields_policy:
        required_fields = req_fields_policy.get("policy_value", [])
        invoice_dict = invoice.model_dump()
        for field in required_fields:
            if not invoice_dict.get(field):
                result.violations.append(f"MISSING_MANDATORY_FIELD_{field.upper()}")

    # 5. BLOCKED_VENDOR
    blocked_policy = next((p for p in policies if p["policy_type"] == "BLOCKED_VENDOR"), None)
    if blocked_policy and blocked_policy.get("policy_value") is True:
        # Determine vendor ID (either from PO if it matched, or we'd have to look it up by name)
        # For our mock, we check if the PO vendor is blocked.
        if match_result.po_exists:
            po = purchase_orders_collection.find_one({"po_number": invoice.po_number})
            if po:
                vendor = vendors_collection.find_one({"vendor_id": po["vendor_id"]})
                if vendor and vendor.get("status") == "BLOCKED":
                    result.violations.append("BLOCKED_VENDOR")
        else:
            # Try to look up vendor directly by name if no PO exists
            vendor = vendors_collection.find_one({"vendor_name": invoice.vendor_name})
            if vendor and vendor.get("status") == "BLOCKED":
                result.violations.append("BLOCKED_VENDOR")

    if len(result.violations) > 0:
        result.policy_passed = False
        
    return result
