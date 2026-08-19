import sys
from database import vendors_collection, purchase_orders_collection, policies_collection
from pymongo.errors import ConnectionFailure
try:
    from services.vector_db import add_policy_to_vector_db
except ImportError:
    add_policy_to_vector_db = None


# 1. VENDORS
VENDORS = [
    {
        "vendor_id": "V001",
        "vendor_name": "ABC Supplies",
        "status": "ACTIVE"
    },
    {
        "vendor_id": "V002",
        "vendor_name": "TechWorld Solutions",
        "status": "ACTIVE"
    },
    {
        "vendor_id": "V003",
        "vendor_name": "Global Office Mart",
        "status": "ACTIVE"
    },
    {
        "vendor_id": "V004",
        "vendor_name": "XYZ Traders",
        "status": "ACTIVE"
    },
    {
        "vendor_id": "V005",
        "vendor_name": "Blocked Electronics",
        "status": "BLOCKED"
    }
]

# 2. PURCHASE ORDERS
PURCHASE_ORDERS = [
    {
        "po_number": "PO-1001",
        "vendor_id": "V001",
        "vendor_name": "ABC Supplies",
        "items": [
            {
                "description": "Laptop",
                "quantity": 2,
                "unit_price": 10000,
                "total": 20000
            }
        ],
        "subtotal": 20000,
        "tax": 3600,
        "total_amount": 23600,
        "status": "ACTIVE"
    },
    {
        "po_number": "PO-1002", # For exact match & amount mismatch testing
        "vendor_id": "V002",
        "vendor_name": "TechWorld Solutions",
        "items": [
            {"description": "Monitor", "quantity": 5, "unit_price": 3000, "total": 15000},
            {"description": "Keyboard", "quantity": 5, "unit_price": 1000, "total": 5000}
        ],
        "subtotal": 20000,
        "tax": 2000,
        "total_amount": 22000,
        "status": "ACTIVE"
    },
    {
        "po_number": "PO-1003", # For vendor mismatch testing
        "vendor_id": "V003",
        "vendor_name": "Global Office Mart",
        "items": [
            {"description": "Office Chairs", "quantity": 5, "unit_price": 5000, "total": 25000}
        ],
        "subtotal": 25000,
        "tax": 2500,
        "total_amount": 27500,
        "status": "ACTIVE"
    },
    {
        "po_number": "PO-1004", # For high-value testing
        "vendor_id": "V004",
        "vendor_name": "XYZ Traders",
        "items": [
            {"description": "Enterprise Server", "quantity": 1, "unit_price": 150000, "total": 150000}
        ],
        "subtotal": 150000,
        "tax": 15000,
        "total_amount": 165000,
        "status": "ACTIVE"
    },
    {
        "po_number": "PO-1005", # For blocked vendor testing
        "vendor_id": "V005",
        "vendor_name": "Blocked Electronics",
        "items": [
            {"description": "Cables", "quantity": 100, "unit_price": 50, "total": 5000}
        ],
        "subtotal": 5000,
        "tax": 500,
        "total_amount": 5500,
        "status": "ACTIVE"
    }
]

# 3. EXPENSE POLICIES
POLICIES = [
    {
        "policy_name": "PO Required",
        "policy_type": "PO_REQUIRED",
        "policy_value": True,
        "description": "Every invoice must reference a valid purchase order."
    },
    {
        "policy_name": "Max PO Variance",
        "policy_type": "MAX_PO_VARIANCE",
        "policy_value": 5,
        "description": "Invoice amount may not exceed PO amount by more than 5%."
    },
    {
        "policy_name": "Approval Threshold",
        "policy_type": "APPROVAL_THRESHOLD",
        "policy_value": 50000,
        "description": "Invoices above ₹50,000 require human approval."
    },
    {
        "policy_name": "Blocked Vendor Check",
        "policy_type": "BLOCKED_VENDOR",
        "policy_value": True,
        "description": "Invoices from blocked vendors must be rejected."
    },
    {
        "policy_name": "Required Invoice Fields",
        "policy_type": "REQUIRED_INVOICE_FIELDS",
        "policy_value": [
            "invoice_id",
            "vendor_name",
            "invoice_date",
            "total_amount"
        ],
        "description": "Missing mandatory invoice fields require human review."
    }
]

# 4. UNSTRUCTURED TEXT POLICIES (RAG)
UNSTRUCTURED_POLICIES = [
    {
        "policy_id": "P_UNSTRUCT_001",
        "text": "Alcoholic beverages are strictly prohibited and will not be reimbursed under any circumstances."
    },
    {
        "policy_id": "P_UNSTRUCT_002",
        "text": "Software subscriptions exceeding $500 per month require explicit IT department approval."
    },
    {
        "policy_id": "P_UNSTRUCT_003",
        "text": "First-class flights are only permitted for international travel exceeding 10 hours."
    }
]

def seed_database():
    try:
        # Check connection
        vendors_collection.database.command('ping')
    except ConnectionFailure:
        print("Error: Could not connect to MongoDB. Please check your MONGODB_URI.")
        sys.exit(1)

    print("Connected to MongoDB successfully. Seeding data...")

    # Upsert Vendors
    v_count = 0
    for v in VENDORS:
        result = vendors_collection.update_one(
            {"vendor_id": v["vendor_id"]},
            {"$set": v},
            upsert=True
        )
        if result.upserted_id or result.modified_count > 0:
            v_count += 1
    
    # Upsert POs
    po_count = 0
    for po in PURCHASE_ORDERS:
        result = purchase_orders_collection.update_one(
            {"po_number": po["po_number"]},
            {"$set": po},
            upsert=True
        )
        if result.upserted_id or result.modified_count > 0:
            po_count += 1

    # Upsert Policies
    p_count = 0
    for p in POLICIES:
        result = policies_collection.update_one(
            {"policy_name": p["policy_name"]},
            {"$set": p},
            upsert=True
        )
        if result.upserted_id or result.modified_count > 0:
            p_count += 1

    # Print Summary
    print("\n--- SEED SUMMARY ---")
    print(f"Vendors inserted/updated: {v_count}")
    print(f"Purchase Orders inserted/updated: {po_count}")
    print(f"Policies inserted/updated: {p_count}")
    print("--------------------")

    # Upsert Unstructured Policies into Vector DB
    if add_policy_to_vector_db:
        print("\nSeeding Vector DB with unstructured policies...")
        u_count = 0
        for up in UNSTRUCTURED_POLICIES:
            add_policy_to_vector_db(up["policy_id"], up["text"])
            u_count += 1
        print(f"Unstructured Policies inserted into Vector DB: {u_count}")
        print("--------------------")

    # Verification
    print("\n--- DATABASE VERIFICATION ---")
    
    # 1. Collection Counts
    total_vendors = vendors_collection.count_documents({})
    total_pos = purchase_orders_collection.count_documents({})
    total_policies = policies_collection.count_documents({})
    
    print(f"Total Vendors in DB: {total_vendors}")
    print(f"Total Purchase Orders in DB: {total_pos}")
    print(f"Total Policies in DB: {total_policies}")

    # 2. Sample Data
    sample_vendor = vendors_collection.find_one({"vendor_id": "V001"})
    print(f"\nSample Vendor: {sample_vendor.get('vendor_name')} (Status: {sample_vendor.get('status')})")

    sample_po = purchase_orders_collection.find_one({"po_number": "PO-1001"})
    print(f"Sample PO: {sample_po.get('po_number')} (Total: {sample_po.get('total_amount')})")
    
    sample_policy = policies_collection.find_one({"policy_type": "MAX_PO_VARIANCE"})
    print(f"Sample Policy: {sample_policy.get('policy_name')} (Value: {sample_policy.get('policy_value')}%)")

    # 3. Relationship Check
    missing_vendors = []
    all_pos = purchase_orders_collection.find({})
    for po in all_pos:
        vendor = vendors_collection.find_one({"vendor_id": po["vendor_id"]})
        if not vendor:
            missing_vendors.append(po["po_number"])
    
    if missing_vendors:
        print(f"\nWARNING: Found POs with missing Vendor references: {missing_vendors}")
    else:
        print("\nAll POs successfully reference a valid vendor_id!")

if __name__ == "__main__":
    seed_database()
