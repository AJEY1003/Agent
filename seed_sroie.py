import os
import json
import glob
from database import vendors_collection, purchase_orders_collection

SROIE_KEY_DIR = r"c:\Users\LENOVO\Desktop\agent\ICDAR-2019-SROIE\data\key"

def seed_sroie():
    print(f"Seeding SROIE data from {SROIE_KEY_DIR}...")
    files = glob.glob(os.path.join(SROIE_KEY_DIR, "*.json"))
    
    if not files:
        print("No JSON files found in the directory!")
        return

    v_count = 0
    po_count = 0
    
    for file in files:
        basename = os.path.basename(file)
        file_id = os.path.splitext(basename)[0] # e.g., '000'
        
        try:
            with open(file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            print(f"Failed to read {file}: {e}")
            continue
            
        company_name = data.get("company", "Unknown Vendor").strip()
        total_str = data.get("total", "0.0")
        
        # Clean total string
        try:
            # Some totals might have commas or currency symbols
            clean_total = total_str.replace(',', '').replace('RM', '').replace('$', '').strip()
            total_float = float(clean_total)
        except ValueError:
            total_float = 0.0
            
        vendor_id = f"V-SROIE-{file_id}"
        po_number = f"PO-SROIE-{file_id}"
        
        # Create Vendor
        vendor = {
            "vendor_id": vendor_id,
            "vendor_name": company_name,
            "status": "ACTIVE"
        }
        
        # Create Purchase Order
        po = {
            "po_number": po_number,
            "vendor_id": vendor_id,
            "vendor_name": company_name,
            "items": [
                {
                    "description": "General Receipt Items",
                    "quantity": 1,
                    "unit_price": total_float,
                    "total": total_float
                }
            ],
            "subtotal": total_float,
            "tax": 0.0,
            "total_amount": total_float,
            "status": "ACTIVE"
        }
        
        # Upsert to MongoDB
        vendors_collection.update_one({"vendor_id": vendor_id}, {"$set": vendor}, upsert=True)
        purchase_orders_collection.update_one({"po_number": po_number}, {"$set": po}, upsert=True)
        
        v_count += 1
        po_count += 1
        
    print(f"Successfully seeded {v_count} vendors and {po_count} purchase orders from SROIE dataset!")

if __name__ == "__main__":
    seed_sroie()
