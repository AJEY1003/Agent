from typing import TypedDict, List, Optional
from models.invoice import InvoiceSchema
from agents.matcher import MatchResult
from agents.policy_checker import PolicyResult
from agents.policy_rag import RAGPolicyResult
from agents.decision import DecisionResult

class GraphState(TypedDict):
    invoice_id: str
    raw_input: str
    input_type: str # TEXT, PDF, IMAGE
    extracted_invoice: Optional[InvoiceSchema]
    po_match_result: Optional[MatchResult]
    policy_result: Optional[PolicyResult]
    rag_policy_result: Optional[RAGPolicyResult]
    decision_result: Optional[DecisionResult]
    human_decision: Optional[str] # APPROVE or REJECT
    agent_trace: List[str]
