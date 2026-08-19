import fitz

doc = fitz.open()
page = doc.new_page()

text = """==================================================
                   INVOICE
==================================================

[VENDOR DETAILS]
Name: Global Tech Supplies Ltd.
Address: 789 Silicon Valley Road, San Jose, CA 95192
Phone: (408) 555-9922
Email: billing@globaltech.com

[INVOICE INFO]
Invoice ID: INV-2023-9988
Date: November 01, 2023
Due Date: December 01, 2023
PO Number: PO-88392

[BILL TO]
Company: Acme Innovations
Contact: Sarah Johnson
Address: 456 Innovation Blvd, Los Angeles, CA 90012
Phone: (213) 555-0199
Email: accountspayable@acme.co

[SHIP TO]
Company: Acme Innovations Warehouse
Contact: Receiving Department
Address: 789 Logistics Way, Dock 4, Commerce, CA 90040
Phone: (323) 555-8811
Email: receiving@acme.co

==================================================
LINE ITEMS
==================================================
1. Description: High-Performance Server Rack (42U)
   Quantity: 2
   Unit: Units
   Unit Price: 1500.00
   Total: 3000.00

2. Description: Enterprise SSD Storage (4TB)
   Quantity: 10
   Unit: Drives
   Unit Price: 250.00
   Total: 2500.00

3. Description: Managed Network Switches (48-port)
   Quantity: 4
   Unit: Switches
   Unit Price: 800.00
   Total: 3200.00

4. Description: On-Site Installation and Setup
   Quantity: 15
   Unit: Hours
   Unit Price: 120.00
   Total: 1800.00

==================================================
FINANCIAL SUMMARY
==================================================
Subtotal: 10500.00
Discount: 500.00
Tax: 850.00
Total Amount: 10850.00
Currency: USD

Payment Terms: Net 30
Notes: Thank you for your business. Please include the Invoice ID on your check.
"""
page.insert_text((50, 50), text, fontsize=10)
doc.save('detailed_test_invoice.pdf')
