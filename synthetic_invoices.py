# Deterministic Synthetic Invoice Test Cases (Raw Text)
# These simulate the raw text output from an OCR/Vision process.
# They will be fed into the Extraction Agent (Phase 4).

SYNTHETIC_INVOICES = {
    "test_1_perfect_match": """
INVOICE
-------
Invoice ID: INV-001
Date: 2023-10-27
Vendor: ABC Supplies
PO Number: PO-1001

Items:
- Laptop | Qty: 2 | Unit Price: 10000 | Total: 20000

Subtotal: 20000
Tax: 3600
Total Amount: 23600
""",

    "test_2_amount_mismatch": """
INVOICE
-------
Invoice ID: INV-002
Date: 2023-10-28
Vendor: TechWorld Solutions
PO Number: PO-1002

Items:
- Monitor | Qty: 5 | Unit Price: 3000 | Total: 15000
- Keyboard | Qty: 5 | Unit Price: 1500 | Total: 7500

Subtotal: 22500
Tax: 2000
Total Amount: 24500 
# Note: Actual PO total is 22000, creating an amount variance exception.
""",

    "test_3_missing_po": """
INVOICE
-------
Invoice ID: INV-003
Date: 2023-10-29
Vendor: ABC Supplies
# Note: PO Number is missing completely.

Items:
- Office Supplies | Qty: 1 | Unit Price: 5000 | Total: 5000

Subtotal: 5000
Tax: 500
Total Amount: 5500
""",

    "test_4_vendor_mismatch": """
INVOICE
-------
Invoice ID: INV-004
Date: 2023-10-30
Vendor: Imposter Mart 
# Note: PO-1003 is actually for "Global Office Mart".
PO Number: PO-1003

Items:
- Office Chairs | Qty: 5 | Unit Price: 5000 | Total: 25000

Subtotal: 25000
Tax: 2500
Total Amount: 27500
""",

    "test_5_blocked_vendor": """
INVOICE
-------
Invoice ID: INV-005
Date: 2023-10-31
Vendor: Blocked Electronics
PO Number: PO-1005

Items:
- Cables | Qty: 100 | Unit Price: 50 | Total: 5000

Subtotal: 5000
Tax: 500
Total Amount: 5500
""",

    "test_6_high_value": """
INVOICE
-------
Invoice ID: INV-006
Date: 2023-11-01
Vendor: XYZ Traders
PO Number: PO-1004

Items:
- Enterprise Server | Qty: 1 | Unit Price: 150000 | Total: 150000

Subtotal: 150000
Tax: 15000
Total Amount: 165000
# Note: This is > 50000 approval threshold, requires HITL.
""",

    "test_7_policy_violation_missing_fields": """
INVOICE
-------
# Missing Invoice ID and Date to intentionally violate the REQUIRED_INVOICE_FIELDS policy.
Vendor: ABC Supplies
PO Number: PO-1001

Items:
- Laptop | Qty: 2 | Unit Price: 10000 | Total: 20000

Subtotal: 20000
Tax: 3600
Total Amount: 23600
""",

    "test_8_rag_policy_violation_alcohol": """
INVOICE
-------
Invoice ID: INV-008
Date: 2023-11-02
Vendor: ABC Supplies
PO Number: PO-1001

Items:
- Office Supplies | Qty: 1 | Unit Price: 50 | Total: 50
- Fine Irish Whiskey (Team Building) | Qty: 2 | Unit Price: 100 | Total: 200

Subtotal: 250
Tax: 25
Total Amount: 275
# Note: This contains alcohol, violating unstructured RAG policy P_UNSTRUCT_001.
"""
}
