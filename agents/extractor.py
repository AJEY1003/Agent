from langchain_core.prompts import ChatPromptTemplate
from services.llm import get_llm
from models.invoice import InvoiceSchema

def extract_invoice_data(raw_text: str) -> InvoiceSchema:
    """
    Extraction Agent: Converts raw invoice text into structured Pydantic data using the LLM Service.
    It performs no PO matching or policy decisions.
    """
    llm = get_llm()
    structured_llm = llm.with_structured_output(InvoiceSchema)
    
    system_prompt = (
        "You are an invoice document extraction agent.\n"
        "Read the complete invoice text/document and extract every relevant structured field.\n"
        "Return ONLY the structured InvoiceSchema.\n"
        "Extract:\n"
        "- invoice ID\n"
        "- vendor details\n"
        "- invoice date\n"
        "- due date\n"
        "- PO number\n"
        "- bill-to details\n"
        "- ship-to details\n"
        "- every line item\n"
        "- quantity\n"
        "- unit\n"
        "- unit price\n"
        "- line total\n"
        "- subtotal\n"
        "- tax\n"
        "- discount\n"
        "- total amount\n"
        "- currency\n"
        "- payment terms\n"
        "- notes\n\n"
        "Do not infer or invent information.\n"
        "If a field is not present, return null. Never hallucinate a PO number.\n"
        "Extract ALL line items, not only the first item.\n"
        "Keep line-item descriptions faithful to the invoice. Extract quantity separately from unit.\n"
        "Extract unit price separately. Extract line-item total separately.\n"
        "Extract vendor information separately from Bill To and Ship To information. Do not confuse vendor, customer/bill-to, and ship-to.\n"
        "Preserve currency.\n"
        "Do not perform PO matching, policy validation, risk analysis, or approval decisions. Your only responsibility is accurate invoice extraction."
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "Raw OCR Text:\n{raw_text}")
    ])
    
    chain = prompt | structured_llm
    
    return chain.invoke({"raw_text": raw_text})
