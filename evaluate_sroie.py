import time
import requests
import json
import os
import glob

API_URL = "http://localhost:8000"
TIMEOUT_SECONDS = 60
NUM_SAMPLES = int(os.environ.get("SROIE_EVAL_SAMPLES", 2))

SROIE_IMG_DIR = "ICDAR-2019-SROIE/data/img"
SROIE_KEY_DIR = "ICDAR-2019-SROIE/data/key"

def parse_numeric(val):
    if not val:
        return None
    val = str(val).replace(",", "").replace("$", "").replace("Rp", "").replace("RM", "").strip()
    try:
        return float(val)
    except:
        return None

def fuzzy_match(expected, actual):
    if expected is None and actual is None:
        return True
    if expected is None or actual is None:
        return False
    expected = str(expected).lower().strip()
    actual = str(actual).lower().strip()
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

def run_sroie_evaluation():
    print(f"Loading up to {NUM_SAMPLES} samples from local SROIE dataset...")
    
    img_files = sorted(glob.glob(os.path.join(SROIE_IMG_DIR, "*.jpg")))
    
    if not img_files:
        print("No images found in SROIE directory!")
        return

    results = []
    
    metrics = {
        "Vendor Name": {"eval": 0, "correct": 0},
        "Total Amount": {"eval": 0, "correct": 0}
    }
    
    count = 0
    for img_path in img_files:
        if count >= NUM_SAMPLES:
            break
            
        base_name = os.path.basename(img_path)
        file_id = os.path.splitext(base_name)[0]
        key_path = os.path.join(SROIE_KEY_DIR, f"{file_id}.json")
        
        if not os.path.exists(key_path):
            continue
            
        print(f"Processing sample {count + 1}/{NUM_SAMPLES} ({base_name})...")
        
        with open(key_path, "r", encoding="utf-8") as f:
            try:
                gt_json = json.load(f)
            except:
                print(f"  Failed to parse GT JSON for {file_id}")
                continue
                
        expected_vendor = gt_json.get("company")
        expected_total = parse_numeric(gt_json.get("total"))
        
        sample_result = {
            "sample_id": file_id,
            "expected": {"vendor_name": expected_vendor, "total_amount": expected_total},
            "extracted": None,
            "error": None,
            "fields": {}
        }
        
        try:
            # 1. Upload
            with open(img_path, "rb") as img_f:
                files = {'file': (base_name, img_f, 'image/jpeg')}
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
            if expected_vendor:
                metrics["Vendor Name"]["eval"] += 1
                if fuzzy_match(expected_vendor, extracted_data.get("vendor_name")):
                    metrics["Vendor Name"]["correct"] += 1
                    sample_result["fields"]["vendor_name"] = "PASS"
                else:
                    sample_result["fields"]["vendor_name"] = "FAIL"
                    
            # Total Amount
            if expected_total is not None:
                metrics["Total Amount"]["eval"] += 1
                if numeric_match(expected_total, extracted_data.get("total_amount")):
                    metrics["Total Amount"]["correct"] += 1
                    sample_result["fields"]["total_amount"] = "PASS"
                else:
                    sample_result["fields"]["total_amount"] = "FAIL"
            
        except Exception as e:
            sample_result["error"] = str(e)
            print(f"  Error on sample {file_id}: {e}")
            
        results.append(sample_result)
        count += 1
        
    # --- Generate Report ---
    print("\n============================================================")
    print("SROIE EXTRACTION EVALUATION")
    print("============================================================")
    print("Dataset: ICDAR 2019 SROIE")
    print(f"Samples Evaluated: {count}\n")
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
    print(f"\nSuccessful Samples: {successful}/{count}")
    print(f"Failed Samples: {count - successful}/{count}")
    print("============================================================\n")
    
    for r in results:
        if r["error"] is None:
            for field, status in r["fields"].items():
                if status == "FAIL":
                    print(f"Sample: {r['sample_id']}")
                    print(f"Field: {field}")
                    print(f"Expected: {r['expected'].get(field, r['expected'])}")
                    if r["extracted"]:
                        print(f"Actual: {r['extracted'].get(field, r['extracted'])}")
                    print("Result: FAIL\n")
                    
    # Save to JSON
    with open("sroie_evaluation_results.json", "w") as f:
        json.dump({
            "dataset": "SROIE",
            "sample_count": count,
            "timestamp": time.time(),
            "field_metrics": metrics,
            "per_sample_results": results
        }, f, indent=2)
        
    print("Saved detailed results to sroie_evaluation_results.json")

if __name__ == "__main__":
    run_sroie_evaluation()
