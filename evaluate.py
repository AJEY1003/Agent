import time
import requests
from synthetic_invoices import SYNTHETIC_INVOICES
from database import invoices_collection, policies_collection

API_URL = "http://localhost:8000"
TIMEOUT_SECONDS = 30

def fetch_approval_threshold():
    policy = policies_collection.find_one({"policy_type": "APPROVAL_THRESHOLD"})
    if policy:
        return policy.get("policy_value", 50000)
    return 50000

APPROVAL_THRESHOLD = fetch_approval_threshold()

TEST_CASES = [
    {
        "name": "Perfect Match",
        "key": "test_1_perfect_match",
        "expected_decision": "AUTO_APPROVE",
        "expected_exceptions_keywords": []
    },
    {
        "name": "Amount Mismatch",
        "key": "test_2_amount_mismatch",
        "expected_decision": "HUMAN_REVIEW",
        "expected_exceptions_keywords": ["AMOUNT_MISMATCH", "VARIANCE", "AMOUNT_VARIANCE_EXCEEDED"]
    },
    {
        "name": "Missing PO",
        "key": "test_3_missing_po",
        "expected_decision": "HUMAN_REVIEW",
        "expected_exceptions_keywords": ["MISSING_PO_NUMBER", "PO_REQUIRED_VIOLATION"]
    },
    {
        "name": "Vendor Mismatch",
        "key": "test_4_vendor_mismatch",
        "expected_decision": "HUMAN_REVIEW",
        "expected_exceptions_keywords": ["VENDOR_MISMATCH"]
    },
    {
        "name": "Blocked Vendor",
        "key": "test_5_blocked_vendor",
        "expected_decision": "REJECT",
        "expected_exceptions_keywords": ["BLOCKED_VENDOR"]
    },
    {
        "name": "High Value",
        "key": "test_6_high_value",
        "expected_decision": "HUMAN_REVIEW",
        "expected_exceptions_keywords": ["APPROVAL_THRESHOLD", "APPROVAL_THRESHOLD_EXCEEDED"]
    },
    {
        "name": "Missing Fields",
        "key": "test_7_policy_violation_missing_fields",
        "expected_decision": "HUMAN_REVIEW",
        "expected_exceptions_keywords": ["REQUIRED_INVOICE_FIELDS", "MISSING_MANDATORY_FIELD"]
    },
    {
        "name": "RAG Policy (Alcohol)",
        "key": "test_8_rag_policy_violation_alcohol",
        "expected_decision": "HUMAN_REVIEW",
        "expected_exceptions_keywords": ["RAG", "Alcohol", "Policy Violation (RAG)"]
    }
]

def print_result_table(results):
    print("\n============================================================")
    print("MULTI-AGENT INVOICE PIPELINE EVALUATION")
    print("============================================================\n")
    print(f"{'Test':<25} {'Expected':<17} {'Actual':<13} {'Result'}")
    print("-" * 64)
    
    passed_count = 0
    failed_results = []
    
    for r in results:
        status = "PASS" if r['passed'] else "FAIL"
        if r['passed']:
            passed_count += 1
        else:
            failed_results.append(r)
            
        print(f"{r['name']:<25} {r['expected_decision']:<17} {str(r.get('actual_decision', 'N/A')):<13} {status}")
        
    print("-" * 64)
    print(f"\nPassed: {passed_count}/{len(results)}")
    print(f"Failed: {len(failed_results)}/{len(results)}")
    print(f"\nOverall: {'PASS' if passed_count == len(results) else 'FAIL'}")
    print("============================================================\n")
    
    if failed_results:
        print("FAILURE DETAILS:")
        for f in failed_results:
            print(f"\nTest: {f['name']}")
            print(f"Expected Decision: {f['expected_decision']} | Actual: {f.get('actual_decision')}")
            print(f"Expected Exceptions: {f['expected_exceptions_keywords']} | Actual: {f.get('actual_exceptions')}")
            print(f"Invoice ID: {f.get('invoice_id')}")
            print(f"Risk Level: {f.get('risk_level')}")
            print(f"Agent Trace: {f.get('agent_trace')}")
            print(f"Failure Reason: {f.get('reason')}")

def run_evaluations():
    results = []
    
    for test in TEST_CASES:
        name = test["name"]
        raw_text = SYNTHETIC_INVOICES[test["key"]]
        expected_decision = test["expected_decision"]
        
        result_obj = {
            "name": name,
            "expected_decision": expected_decision,
            "expected_exceptions_keywords": test["expected_exceptions_keywords"],
            "passed": False
        }
        
        try:
            # 1. Post to API
            response = requests.post(f"{API_URL}/invoices/process", json={"raw_text": raw_text})
            if response.status_code != 200:
                result_obj["reason"] = f"HTTP {response.status_code}: {response.text}"
                results.append(result_obj)
                continue
                
            invoice_id = response.json().get("invoice_id")
            result_obj["invoice_id"] = invoice_id
            
            # 2. Poll for terminal state
            terminal_states = ["AUTO_APPROVE", "REJECTED", "PENDING_HUMAN_REVIEW", "COMPLETED", "REJECT"]
            start_time = time.time()
            api_status = None
            while time.time() - start_time < TIMEOUT_SECONDS:
                resp = requests.get(f"{API_URL}/invoices/{invoice_id}")
                if resp.status_code == 200:
                    data = resp.json()
                    status = data.get("processing_status")
                    api_status = status
                    if status in terminal_states or data.get("decision") in terminal_states:
                        break
                time.sleep(2)
                
            if api_status not in terminal_states and data.get("decision") not in terminal_states:
                result_obj["reason"] = "Workflow did not reach terminal state within timeout."
                results.append(result_obj)
                continue
                
            # 3. Fetch from MongoDB
            db_invoice = invoices_collection.find_one({"invoice_id": invoice_id})
            if not db_invoice:
                result_obj["reason"] = "Invoice missing from MongoDB"
                results.append(result_obj)
                continue
                
            actual_decision = db_invoice.get("decision")
            actual_exceptions = db_invoice.get("exceptions", [])
            ext_data = db_invoice.get("extracted_data")
            agent_trace = db_invoice.get("agent_trace", [])
            
            result_obj["actual_decision"] = actual_decision
            result_obj["actual_exceptions"] = actual_exceptions
            result_obj["risk_level"] = db_invoice.get("risk_level")
            result_obj["agent_trace"] = agent_trace
            
            # 4. Validations
            
            # Agent Trace validation
            if not agent_trace or len(agent_trace) < 4:
                result_obj["reason"] = "Agent trace is incomplete or missing."
                results.append(result_obj)
                continue
                
            # Extraction Validation
            if not ext_data:
                result_obj["reason"] = "extracted_data is missing from DB."
                results.append(result_obj)
                continue
                
            # Decision Validation
            if actual_decision != expected_decision:
                result_obj["reason"] = f"Decision mismatch. Expected {expected_decision}, got {actual_decision}."
                results.append(result_obj)
                continue
                
            # Exceptions Validation
            expected_keywords = test["expected_exceptions_keywords"]
            if expected_keywords:
                matched_any = False
                for kw in expected_keywords:
                    if any(kw in str(e) for e in actual_exceptions):
                        matched_any = True
                        break
                if not matched_any:
                    result_obj["reason"] = f"Expected exception containing one of {expected_keywords}, got {actual_exceptions}"
                    results.append(result_obj)
                    continue
            else:
                if len(actual_exceptions) > 0:
                    result_obj["reason"] = f"Expected NO exceptions, but got {actual_exceptions}"
                    results.append(result_obj)
                    continue
                    
            # Specific Test Checks
            if name == "Perfect Match":
                if db_invoice.get("risk_level") != "LOW":
                    result_obj["reason"] = f"Risk level not LOW for perfect match. Got {db_invoice.get('risk_level')}"
                    results.append(result_obj)
                    continue
                    
            if name == "Amount Mismatch":
                if db_invoice.get("risk_level") == "LOW":
                    result_obj["reason"] = "Risk level should not be LOW for amount mismatch."
                    results.append(result_obj)
                    continue
                    
            if name == "Missing PO":
                if ext_data.get("po_number") is not None:
                    result_obj["reason"] = "po_number should be null for Missing PO."
                    results.append(result_obj)
                    continue
                    
            if name == "High Value":
                if ext_data.get("total_amount", 0) <= APPROVAL_THRESHOLD:
                    result_obj["reason"] = f"Extracted total {ext_data.get('total_amount')} is not > {APPROVAL_THRESHOLD}"
                    results.append(result_obj)
                    continue

            result_obj["passed"] = True
            results.append(result_obj)
            
        except Exception as e:
            result_obj["reason"] = f"Evaluation script error: {str(e)}"
            results.append(result_obj)
            
    print_result_table(results)

if __name__ == "__main__":
    run_evaluations()
