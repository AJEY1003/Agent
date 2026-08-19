from pydantic import BaseModel, Field
from typing import List
from models.invoice import InvoiceSchema
from services.llm import get_llm
from services.vector_db import search_policies

class RAGPolicyResult(BaseModel):
    policy_passed: bool = Field(description="True if the invoice complies with all retrieved policies, False otherwise.")
    violations: List[str] = Field(description="List of violation descriptions if policy_passed is False. Keep them concise.")
    reasoning: str = Field(description="Brief explanation of the decision based on retrieved policies.")

def evaluate_unstructured_policies(invoice: InvoiceSchema) -> RAGPolicyResult:
    """
    RAG Policy Agent: Evaluates the invoice against unstructured text policies
    retrieved from the vector database.
    """
    # 1. Formulate a search query from the invoice details
    # We focus on vendor and line items since policies usually apply to what is being bought.
    query_parts = []
    if invoice.vendor_name:
        query_parts.append(f"Vendor: {invoice.vendor_name}")
    
    for item in invoice.line_items:
        if item.description:
            query_parts.append(item.description)
            
    query = " ".join(query_parts)
    if not query:
        # Nothing to search
        return RAGPolicyResult(policy_passed=True, violations=[], reasoning="No descriptive items to check.")
        
    # 2. Retrieve relevant policies from Vector DB
    retrieved_policies = search_policies(query, n_results=3)
    
    if not retrieved_policies:
        return RAGPolicyResult(policy_passed=True, violations=[], reasoning="No relevant policies found.")
        
    policies_text = "\n- ".join([""] + retrieved_policies)
    
    # 3. Ask LLM to evaluate the invoice against retrieved policies
    llm = get_llm().with_structured_output(RAGPolicyResult)
    
    invoice_json = invoice.model_dump_json(indent=2)
    
    prompt = f"""You are an expert corporate expense auditor.
You must review the following Invoice against the Retrieved Corporate Policies.

Retrieved Corporate Policies:
{policies_text}

Invoice Details:
{invoice_json}

CRITICAL INSTRUCTIONS:
1. DO NOT INVENT POLICIES. You may ONLY use the policies literally provided in the "Retrieved Corporate Policies" section. If a topic is not mentioned in those specific policies, you must assume it is perfectly fine.
2. ONLY apply a policy if the invoice items CLEARLY fall into the exact category described in the policy text. (e.g., do not apply a 'software' policy to hardware or office supplies, do not apply a 'flight' policy to physical goods).
3. Determine if the invoice violates ANY of the applicable retrieved policies.
4. If it violates an applicable policy, set policy_passed to false and describe the violation concisely.
5. If there are no violations, or no policies apply, set policy_passed to true.
"""
    
    try:
        result = llm.invoke(prompt)
        print(f"RAG Policy Agent result for {invoice.vendor_name}: passed={result.policy_passed}, violations={result.violations}, reasoning={result.reasoning}")
        return result
    except Exception as e:
        print(f"RAG Policy Agent Error: {e}")
        # Fail open if LLM errors out
        return RAGPolicyResult(
            policy_passed=True, 
            violations=[], 
            reasoning=f"Error evaluating unstructured policies: {e}"
        )
