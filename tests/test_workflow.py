import pytest
from fastapi.testclient import TestClient
from main import app
from synthetic_invoices import SYNTHETIC_INVOICES

client = TestClient(app)

def test_1_perfect_match():
    # Expected: AUTO_APPROVE
    response = client.post("/invoices/process", json={"raw_text": SYNTHETIC_INVOICES["test_1_perfect_match"]})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert data["decision"] == "AUTO_APPROVE"
    assert "Decision Agent completed with outcome: AUTO_APPROVE" in data["agent_trace"][-1]

def test_2_amount_mismatch():
    # Expected: HUMAN_REVIEW
    response = client.post("/invoices/process", json={"raw_text": SYNTHETIC_INVOICES["test_2_amount_mismatch"]})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PENDING_HUMAN_REVIEW"
    assert data["decision"] == "HUMAN_REVIEW"

def test_3_missing_po():
    # Expected: HUMAN_REVIEW
    response = client.post("/invoices/process", json={"raw_text": SYNTHETIC_INVOICES["test_3_missing_po"]})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PENDING_HUMAN_REVIEW"
    assert data["decision"] == "HUMAN_REVIEW"

def test_4_vendor_mismatch():
    # Expected: HUMAN_REVIEW
    response = client.post("/invoices/process", json={"raw_text": SYNTHETIC_INVOICES["test_4_vendor_mismatch"]})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PENDING_HUMAN_REVIEW"
    assert data["decision"] == "HUMAN_REVIEW"

def test_5_blocked_vendor():
    # Expected: REJECT
    response = client.post("/invoices/process", json={"raw_text": SYNTHETIC_INVOICES["test_5_blocked_vendor"]})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert data["decision"] == "REJECT"

def test_6_high_value():
    # Expected: HUMAN_REVIEW
    response = client.post("/invoices/process", json={"raw_text": SYNTHETIC_INVOICES["test_6_high_value"]})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PENDING_HUMAN_REVIEW"
    assert data["decision"] == "HUMAN_REVIEW"

def test_7_policy_violation_missing_fields():
    # Expected: HUMAN_REVIEW
    response = client.post("/invoices/process", json={"raw_text": SYNTHETIC_INVOICES["test_7_policy_violation_missing_fields"]})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PENDING_HUMAN_REVIEW"
    assert data["decision"] == "HUMAN_REVIEW"

def test_hitl_resume():
    # First, submit an invoice that will require HUMAN_REVIEW (like test_2)
    response = client.post("/invoices/process", json={"raw_text": SYNTHETIC_INVOICES["test_2_amount_mismatch"]})
    assert response.status_code == 200
    data = response.json()
    
    invoice_id = data["invoice_id"]
    assert data["status"] == "PENDING_HUMAN_REVIEW"
    
    # Check pending endpoint
    pending_res = client.get("/reviews/pending")
    assert pending_res.status_code == 200
    pending_data = pending_res.json()
    assert pending_data["pending_count"] >= 1
    assert any(inv["invoice_id"] == invoice_id for inv in pending_data["invoices"])
    
    # Now, resume it with an approval
    approve_res = client.post(f"/reviews/{invoice_id}/approve")
    assert approve_res.status_code == 200
    
    # Finally, get the invoice to verify the status updated to COMPLETED and decision to APPROVE
    final_res = client.get(f"/invoices/{invoice_id}")
    assert final_res.status_code == 200
    final_data = final_res.json()
    assert final_data["processing_status"] == "COMPLETED"
    assert final_data["decision"] == "APPROVE"
    
    # Check the agent trace has the human action
    assert any("Human reviewer made decision: APPROVE" in step for step in final_data["agent_trace"])
