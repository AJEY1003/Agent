import uuid
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from workflow import workflow
from database import invoices_collection, Invoice, purchase_orders_collection
from datetime import datetime, timezone
import base64
from services.ocr import extract_text_from_document
app = FastAPI(title="Multi-Agent Invoice Workflow")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ProcessRequest(BaseModel):
    raw_text: str

@app.post("/invoices/process")
async def process_invoice(request: ProcessRequest):
    # 1. Generate ID and save initial state to MongoDB invoices collection
    invoice_id = f"INV-{uuid.uuid4().hex[:8].upper()}"
    
    new_invoice = Invoice(
        invoice_id=invoice_id,
        raw_input=request.raw_text,
        processing_status="PROCESSING"
    )
    invoices_collection.insert_one(new_invoice.model_dump())
    
    # 2. Invoke LangGraph workflow
    config = {"configurable": {"thread_id": invoice_id}}
    state_input = {
        "invoice_id": invoice_id,
        "raw_input": request.raw_text,
        "input_type": "TEXT",
        "agent_trace": []
    }
    
    # Run the graph until it finishes OR hits an interrupt
    final_state = None
    for state in workflow.stream(state_input, config=config, stream_mode="values"):
        final_state = state
        
    # Check if the graph was paused (HITL)
    graph_state = workflow.get_state(config)
    is_paused = len(graph_state.next) > 0 and "human_review_node" in graph_state.next
    
    # 3. Update DB based on final_state and pause status
    decision_info = final_state.get("decision_result")
    
    exceptions = []
    if final_state.get("po_match_result"):
        exceptions.extend(final_state.get("po_match_result").exceptions)
    if final_state.get("policy_result"):
        exceptions.extend(final_state.get("policy_result").violations)
    if final_state.get("rag_policy_result") and not final_state.get("rag_policy_result").policy_passed:
        for viol in final_state.get("rag_policy_result").violations:
            exceptions.append(f"Policy Violation (RAG): {viol}")
    
    extracted = final_state.get("extracted_invoice")
    matched_po = None
    if extracted and extracted.po_number:
        po_doc = purchase_orders_collection.find_one({"po_number": extracted.po_number}, {"_id": 0})
        if po_doc:
            matched_po = po_doc
    
    update_data = {
        "extracted_data": extracted.model_dump() if extracted else None,
        "matched_po": matched_po,
        "decision": decision_info.decision if decision_info else None,
        "risk_level": decision_info.risk_level if decision_info else None,
        "exceptions": exceptions,
        "processing_status": "PENDING_HUMAN_REVIEW" if is_paused else "COMPLETED",
        "agent_trace": final_state.get("agent_trace", []),
        "updated_at": datetime.now(timezone.utc)
    }
    
    invoices_collection.update_one({"invoice_id": invoice_id}, {"$set": update_data})
    
    return {
        "invoice_id": invoice_id,
        "status": update_data["processing_status"],
        "decision": update_data["decision"],
        "agent_trace": final_state.get("agent_trace")
    }

@app.post("/invoices/upload")
async def upload_invoice(file: UploadFile = File(...)):
    # 1. Read file and encode to base64
    contents = await file.read()
    base64_data = base64.b64encode(contents).decode('utf-8')
    mime_type = file.content_type or "image/jpeg"
    
    # 2. Extract text using OCR Service
    try:
        raw_text = extract_text_from_document(base64_data, mime_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR Extraction failed: {str(e)}")
        
    # 3. Use the extracted text to process the invoice (reuse process_invoice logic)
    request = ProcessRequest(raw_text=raw_text)
    return await process_invoice(request)

@app.get("/invoices/{invoice_id}")
async def get_invoice(invoice_id: str):
    invoice = invoices_collection.find_one({"invoice_id": invoice_id}, {"_id": 0})
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
        
    # Retrieve the full trace from LangGraph State
    config = {"configurable": {"thread_id": invoice_id}}
    graph_state = workflow.get_state(config)
    
    if graph_state and graph_state.values:
        invoice["agent_trace"] = graph_state.values.get("agent_trace", [])
        
    return invoice

@app.get("/reviews/pending")
async def get_pending_reviews():
    # For the demo, we return ALL invoices so the user can see AUTO_APPROVE and REJECT outcomes as well
    invoices = list(invoices_collection.find(
        {},
        {"_id": 0}
    ))
    return {"invoices": invoices}

@app.post("/reviews/{invoice_id}/{action}")
async def submit_review(invoice_id: str, action: str):
    if action not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")
        
    config = {"configurable": {"thread_id": invoice_id}}
    graph_state = workflow.get_state(config)
    
    if not graph_state or not graph_state.next or "human_review_node" not in graph_state.next:
        raise HTTPException(status_code=400, detail="Invoice is not pending human review")
        
    human_decision = action.upper()
    
    # 1. Update LangGraph state with the human's decision
    workflow.update_state(config, {"human_decision": human_decision})
    
    # 2. Resume the graph by passing None
    for state in workflow.stream(None, config=config, stream_mode="values"):
        pass
        
    # 3. Update DB
    invoices_collection.update_one(
        {"invoice_id": invoice_id}, 
        {"$set": {
            "processing_status": "COMPLETED",
            "decision": human_decision, 
            "updated_at": datetime.now(timezone.utc)
        }}
    )
    
    return {"message": f"Invoice {invoice_id} successfully {action}d and workflow resumed."}
