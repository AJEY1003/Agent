from typing import List
from pydantic import BaseModel
from models.invoice import InvoiceSchema
from agents.matcher import MatchResult
from agents.policy_checker import PolicyResult
from agents.policy_rag import RAGPolicyResult

class DecisionResult(BaseModel):
    risk_level: str = "LOW" # LOW, MEDIUM, HIGH, CRITICAL
    decision: str = "AUTO_APPROVE" # AUTO_APPROVE, HUMAN_REVIEW, REJECT
    reasons: List[str] = []

def make_decision(invoice: InvoiceSchema, match_result: MatchResult, policy_result: PolicyResult, rag_result: RAGPolicyResult = None) -> DecisionResult:
    """
    Decision/Risk Agent: Calculates final risk and routing decision based on deterministic business rules and RAG policies.
    """
    result = DecisionResult()
    
    # Compile all flags
    all_flags = match_result.exceptions + policy_result.violations
    rag_violations = []
    if rag_result and not rag_result.policy_passed:
        rag_violations = rag_result.violations
    
    # 1. Critical Failures (Automatic Rejection)
    if "BLOCKED_VENDOR" in all_flags:
        result.risk_level = "CRITICAL"
        result.decision = "REJECT"
        result.reasons.append("Invoice submitted by a BLOCKED vendor.")
        return result
        
    # 2. High Risk (Mandatory Human Review)
    high_risk_flags = ["PO_NOT_FOUND", "PO_REQUIRED_VIOLATION", "AMOUNT_VARIANCE_EXCEEDED", "APPROVAL_THRESHOLD_EXCEEDED", "AMOUNT_MISMATCH"]
    triggered_high = [flag for flag in all_flags if flag in high_risk_flags]
    
    if triggered_high or rag_violations:
        result.risk_level = "HIGH"
        result.decision = "HUMAN_REVIEW"
        
        # Add RAG Violations
        for r_viol in rag_violations:
            result.reasons.append(f"Policy Violation (RAG): {r_viol}")
            
        for flag in triggered_high:
            if flag == "PO_NOT_FOUND" or flag == "PO_REQUIRED_VIOLATION":
                result.reasons.append("Invoice does not reference a valid Purchase Order.")
            elif flag == "AMOUNT_VARIANCE_EXCEEDED":
                result.reasons.append(f"Invoice variance ({match_result.variance_percentage:.2f}%) exceeds the maximum allowed policy.")
            elif flag == "APPROVAL_THRESHOLD_EXCEEDED":
                result.reasons.append("Invoice amount exceeds the threshold requiring manual approval.")
            elif flag == "AMOUNT_MISMATCH":
                result.reasons.append(f"Invoice total differs from PO total by {match_result.amount_difference}.")
        return result
        
    # 3. Medium Risk (Data discrepancies requiring Human Review)
    medium_risk_flags = ["VENDOR_MISMATCH", "QUANTITY_MISMATCH", "UNIT_PRICE_MISMATCH", "ITEM_COUNT_MISMATCH"]
    missing_fields = [flag for flag in all_flags if flag.startswith("MISSING_MANDATORY_FIELD")]
    
    triggered_medium = [flag for flag in all_flags if flag in medium_risk_flags] + missing_fields
    
    if triggered_medium:
        result.risk_level = "MEDIUM"
        result.decision = "HUMAN_REVIEW"
        for flag in triggered_medium:
            if flag == "VENDOR_MISMATCH":
                result.reasons.append("Vendor name on invoice does not match the PO.")
            elif flag in ["QUANTITY_MISMATCH", "UNIT_PRICE_MISMATCH", "ITEM_COUNT_MISMATCH"]:
                result.reasons.append("Line items on the invoice do not match the PO specifications.")
            elif flag.startswith("MISSING_MANDATORY_FIELD"):
                result.reasons.append(f"Invoice is missing a required field: {flag.split('FIELD_')[-1]}")
        return result
        
    # 4. Low Risk (Happy Path)
    result.risk_level = "LOW"
    result.decision = "AUTO_APPROVE"
    result.reasons.append("Invoice perfectly matches PO and passes all policies.")
    
    return result
