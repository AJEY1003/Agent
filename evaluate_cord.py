import time
import requests
import json
import os
import io
from datasets import load_dataset
from PIL import Image

API_URL = "http://localhost:8000"
TIMEOUT_SECONDS = 60
NUM_SAMPLES = int(os.environ.get("CORD_EVAL_SAMPLES", 20))

def parse_numeric(val):
    if not val:
        return None
    val = str(val).replace(",", "").replace("$", "").replace("Rp", "").replace("IDR", "").strip()
    try:
        return float(val)
    except:
        return None

def normalize_cord_ground_truth(gt):
    """Normalizes CORD gt_parse JSON into an expected schema."""
    parse = gt.get("gt_parse", {})
    
    # Store
    vendor = None
    store_party = parse.get("store_party", {})
    if isinstance(store_party, dict):
        vendor = store_party.get("nm")
        
    # Total
    total = parse.get("total", {})
    total_amount = None
    if isinstance(total, dict):
        total_amount = parse_numeric(total.get("total_price"))
        
    # Subtotal/Tax
    sub_total = parse.get("sub_total", {})
    subtotal_val = None
    tax_val = None
    if isinstance(sub_total, dict):
        subtotal_val = parse_numeric(sub_total.get("subtotal_price"))
        tax_val = parse_numeric(sub_total.get("tax_price"))
        
    # Line Items
    menu = parse.get("menu", [])
    if isinstance(menu, dict):
        menu = [menu] # Sometimes it's a dict if there's only one item
        
    expected_items = []
    for item in menu:
        if isinstance(item, list):
            # Sometimes nested lists in CORD
            for sub_item in item:
                if isinstance(sub_item, dict):
                    expected_items.append({
                        "description": sub_item.get("nm"),
                        "quantity": parse_numeric(sub_item.get("cnt")),
                        "unit_price": parse_numeric(sub_item.get("unitprice")),
                        "total": parse_numeric(sub_item.get("price"))
                    })
        elif isinstance(item, dict):
            expected_items.append({
                "description": item.get("nm"),
                "quantity": parse_numeric(item.get("cnt")),
                "unit_price": parse_numeric(item.get("unitprice")),
                "total": parse_numeric(item.get("price"))
            })
            
    return {
        "vendor_name": vendor,
        "total_amount": total_amount,
        "subtotal": subtotal_val,
        "tax": tax_val,
        "line_items": expected_items
    }

def fuzzy_match(expected, actual):
    if expected is None and actual is None:
        return True
    if expected is None or actual is None:
        return False
    expected = str(expected).lower().strip()
    actual = str(actual).lower().strip()
    # Simple subset match
    return expected in actual or actual in expected

def numeric_match(expected, actual, tolerance=1.0):
    if expected is None and actual is None:
        return True
    if expected is None or actual is None:
        return False
    try:
        return abs(float(expected) - float(actual)) <= tolerance
    except:
        return False

def run_cord_evaluation():
    print(f"Loading {NUM_SAMPLES} samples from naver-clova-ix/cord-v2 validation split...")
    try:
        ds = load_dataset('naver-clova-ix/cord-v2', split='validation', streaming=True)
    except Exception as e:
        print(f"Failed to load dataset: {e}")
        return
        
    results = []
    
    # Global metrics
    metrics = {
        "Vendor Name": {"eval": 0, "correct": 0},
        "Total Amount": {"eval": 0, "correct": 0},
        "Subtotal": {"eval": 0, "correct": 0},
        "Tax": {"eval": 0, "correct": 0},
        "Line Item Count": {"eval": 0, "correct": 0},
    }
    
    count = 0
    for sample in ds:
        if count >= NUM_SAMPLES:
            break
            
        print(f"Processing sample {count + 1}/{NUM_SAMPLES}...")
        
        # Extract Image
        image = sample["image"]
        img_byte_arr = io.BytesIO()
        image.save(img_byte_arr, format='PNG')
        img_bytes = img_byte_arr.getvalue()
        
        # Ground Truth
        gt_json = json.loads(sample["ground_truth"])
        expected = normalize_cord_ground_truth(gt_json)
        
        sample_result = {
            "sample_index": count,
            "expected": expected,
            "extracted": None,
            "error": None,
            "fields": {}
        }
        
        try:
            # 1. Upload
            files = {'file': ('receipt.png', img_bytes, 'image/png')}
            resp = requests.post(f"{API_URL}/invoices/upload", files=files)
            if resp.status_code != 200:
                raise Exception(f"Upload failed: {resp.text}")
                
            invoice_id = resp.json().get("invoice_id")
            sample_result["invoice_id"] = invoice_id
            
            # 2. Poll for completion
            start = time.time()
            extracted_data = None
            while time.time() - start < TIMEOUT_SECONDS:
                status_resp = requests.get(f"{API_URL}/invoices/{invoice_id}")
                if status_resp.status_code == 200:
                    data = status_resp.json()
                    status = data.get("processing_status")
                    if status in ["AUTO_APPROVED", "REJECTED", "PENDING_HUMAN_REVIEW", "COMPLETED"]:
                        extracted_data = data.get("extracted_data")
                        break
                time.sleep(2)
                
            if not extracted_data:
                raise Exception("Workflow did not complete or extract data within timeout.")
                
            sample_result["extracted"] = extracted_data
            
            # 3. Compare Fields
            
            # Vendor
            if expected["vendor_name"]:
                metrics["Vendor Name"]["eval"] += 1
                if fuzzy_match(expected["vendor_name"], extracted_data.get("vendor_name")):
                    metrics["Vendor Name"]["correct"] += 1
                    sample_result["fields"]["vendor_name"] = "PASS"
                else:
                    sample_result["fields"]["vendor_name"] = "FAIL"
                    
            # Total Amount
            if expected["total_amount"] is not None:
                metrics["Total Amount"]["eval"] += 1
                if numeric_match(expected["total_amount"], extracted_data.get("total_amount")):
                    metrics["Total Amount"]["correct"] += 1
                    sample_result["fields"]["total_amount"] = "PASS"
                else:
                    sample_result["fields"]["total_amount"] = "FAIL"
                    
            # Subtotal
            if expected["subtotal"] is not None:
                metrics["Subtotal"]["eval"] += 1
                if numeric_match(expected["subtotal"], extracted_data.get("subtotal")):
                    metrics["Subtotal"]["correct"] += 1
                    sample_result["fields"]["subtotal"] = "PASS"
                else:
                    sample_result["fields"]["subtotal"] = "FAIL"
                    
            # Tax
            if expected["tax"] is not None:
                metrics["Tax"]["eval"] += 1
                if numeric_match(expected["tax"], extracted_data.get("tax")):
                    metrics["Tax"]["correct"] += 1
                    sample_result["fields"]["tax"] = "PASS"
                else:
                    sample_result["fields"]["tax"] = "FAIL"
                    
            # Line Items Count
            metrics["Line Item Count"]["eval"] += 1
            expected_count = len(expected["line_items"])
            actual_count = len(extracted_data.get("line_items", []))
            if expected_count == actual_count:
                metrics["Line Item Count"]["correct"] += 1
                sample_result["fields"]["line_item_count"] = "PASS"
            else:
                sample_result["fields"]["line_item_count"] = "FAIL"
            
        except Exception as e:
            sample_result["error"] = str(e)
            print(f"  Error on sample {count}: {e}")
            
        results.append(sample_result)
        count += 1
        
    # --- Generate Report ---
    print("\n============================================================")
    print("CORD EXTRACTION EVALUATION")
    print("============================================================")
    print("Dataset: naver-clova-ix/cord-v2")
    print("Split: validation")
    print(f"Samples: {NUM_SAMPLES}\n")
    print(f"{'Field':<30} {'Accuracy'}")
    print("-" * 60)
    
    total_eval = 0
    total_correct = 0
    
    for field, m in metrics.items():
        if m["eval"] > 0:
            acc = (m["correct"] / m["eval"]) * 100
            print(f"{field:<30} {acc:.1f}% ({m['correct']}/{m['eval']})")
            total_eval += m["eval"]
            total_correct += m["correct"]
        else:
            print(f"{field:<30} N/A (Not in GT)")
            
    print("-" * 60)
    if total_eval > 0:
        overall = (total_correct / total_eval) * 100
        print(f"{'Overall Field Accuracy':<30} {overall:.1f}%")
        
    successful = len([r for r in results if r["error"] is None])
    print(f"\nSuccessful Samples: {successful}/{NUM_SAMPLES}")
    print(f"Failed Samples: {NUM_SAMPLES - successful}/{NUM_SAMPLES}")
    print("============================================================\n")
    
    # Print failures
    for r in results:
        if r["error"] is None:
            for field, status in r["fields"].items():
                if status == "FAIL":
                    print(f"Sample: {r['sample_index']}")
                    print(f"Field: {field}")
                    print(f"Expected: {r['expected'].get(field, r['expected'])}") # safe dict fallback
                    if r["extracted"]:
                        print(f"Actual: {r['extracted'].get(field, r['extracted'])}")
                    print("Result: FAIL\n")
                    
    # Save to JSON
    with open("cord_evaluation_results.json", "w") as f:
        json.dump({
            "dataset": "naver-clova-ix/cord-v2",
            "split": "validation",
            "sample_count": NUM_SAMPLES,
            "timestamp": time.time(),
            "field_metrics": metrics,
            "per_sample_results": results
        }, f, indent=2)
        
    print("Saved detailed results to cord_evaluation_results.json")

if __name__ == "__main__":
    run_cord_evaluation()
