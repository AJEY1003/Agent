import fitz
import requests

# 1. Create a dummy PDF
doc = fitz.open()
page = doc.new_page()
text = """Vendor:
Tech Solutions Inc.

Invoice:
INV-2023-001

Invoice Date:
October 15, 2023

Due Date:
November 14, 2023

Bill To:
Acme Innovations

Ship To:
Acme Innovations

Line items:

1. Web Design Services
   Description: Responsive website development
   Quantity: 1
   Unit Price: 3200.00
   Total: 3200.00

Subtotal:
3200.00

Tax:
0.00

Total:
3200.00

Payment Terms:
Net 30"""
page.insert_text((50, 50), text)
doc.save('test_invoice.pdf')

# 2. Upload the PDF to our endpoint
url = 'http://localhost:8000/invoices/upload'
files = {'file': ('test_invoice.pdf', open('test_invoice.pdf', 'rb'), 'application/pdf')}
response = requests.post(url, files=files)

print(response.status_code)
print(response.json())
