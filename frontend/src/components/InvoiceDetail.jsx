import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowLeft } from 'lucide-react'

export default function InvoiceDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [invoice, setInvoice] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchInvoice()
  }, [id])

  const fetchInvoice = async () => {
    try {
      const res = await fetch(`http://localhost:8000/invoices/${id}`)
      if (res.ok) {
        setInvoice(await res.json())
      }
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const handleDecision = async (action) => {
    try {
      const res = await fetch(`http://localhost:8000/reviews/${id}/${action}`, { method: 'POST' })
      if (res.ok) {
        navigate('/')
      }
    } catch (e) {
      console.error(e)
    }
  }

  if (loading) return <div style={{ padding: 40 }}>Loading...</div>
  if (!invoice) return <div style={{ padding: 40 }}>Invoice not found.</div>

  const isPending = invoice.processing_status === 'PENDING_HUMAN_REVIEW'
  const ext = invoice.extracted_data || {}

  const renderContact = (contact, title) => (
    <div className="card" style={{ flex: '1 1 300px' }}>
      <h4 style={{ margin: '0 0 12px 0', borderBottom: '1px solid #e2e8f0', paddingBottom: 8 }}>{title}</h4>
      <div className="flex flex-col gap-2" style={{ fontSize: 14 }}>
        <p><strong>Company:</strong> {contact?.company_name || 'Not found'}</p>
        <p><strong>Contact:</strong> {contact?.contact_name || 'Not found'}</p>
        <p><strong>Address:</strong> {contact?.address || 'Not found'}</p>
        <p><strong>Phone:</strong> {contact?.phone || 'Not found'}</p>
        <p><strong>Email:</strong> {contact?.email || 'Not found'}</p>
      </div>
    </div>
  )

  return (
    <div>
      <button className="btn" style={{ marginBottom: 24, padding: 0, color: 'var(--text-muted)', background: 'transparent' }} onClick={() => navigate('/')}>
        <div className="flex align-center gap-2"><ArrowLeft size={16} /> Back to Queue</div>
      </button>

      <div className="flex justify-between align-center" style={{ marginBottom: 24 }}>
        <div>
          <h2>Invoice {ext.invoice_id || invoice.invoice_id}</h2>
          <p style={{ color: 'var(--text-muted)' }}>Date: {ext.invoice_date || 'Not found'}</p>
        </div>
        {isPending && (
          <div className="flex gap-4">
            <button className="btn btn-danger" onClick={() => handleDecision('reject')}>REJECT INVOICE</button>
            <button className="btn btn-success" onClick={() => handleDecision('approve')}>APPROVE INVOICE</button>
          </div>
        )}
      </div>

      {invoice.exceptions && invoice.exceptions.length > 0 && (
        <div className="card" style={{ background: '#fef2f2', borderColor: '#fecaca', marginBottom: 24 }}>
          <div className="flex align-center gap-2" style={{ color: '#991b1b', marginBottom: 16 }}>
            <AlertCircle size={20} />
            <h3 style={{ margin: 0, color: 'inherit' }}>Exceptions Flagged</h3>
          </div>
          <ul style={{ color: '#991b1b', margin: 0, paddingLeft: 20 }}>
            {invoice.exceptions.map((ex, i) => <li key={i}>{ex}</li>)}
          </ul>
        </div>
      )}

      <div className="flex gap-4 flex-wrap" style={{ marginBottom: 24 }}>
        <div className="card" style={{ flex: '1 1 300px' }}>
          <h4 style={{ margin: '0 0 12px 0', borderBottom: '1px solid #e2e8f0', paddingBottom: 8 }}>Invoice Information</h4>
          <div className="flex flex-col gap-2" style={{ fontSize: 14 }}>
            <p><strong>Invoice ID:</strong> {ext.invoice_id || 'Not found'}</p>
            <p><strong>PO Number:</strong> {ext.po_number || 'Not found'}</p>
            <p><strong>Invoice Date:</strong> {ext.invoice_date || 'Not found'}</p>
            <p><strong>Due Date:</strong> {ext.due_date || 'Not found'}</p>
          </div>
        </div>

        <div className="card" style={{ flex: '1 1 300px' }}>
          <h4 style={{ margin: '0 0 12px 0', borderBottom: '1px solid #e2e8f0', paddingBottom: 8 }}>Vendor Details</h4>
          <div className="flex flex-col gap-2" style={{ fontSize: 14 }}>
            <p><strong>Name:</strong> {ext.vendor_name || 'Not found'}</p>
            <p><strong>Address:</strong> {ext.vendor_address || 'Not found'}</p>
            <p><strong>Phone:</strong> {ext.vendor_phone || 'Not found'}</p>
            <p><strong>Email:</strong> {ext.vendor_email || 'Not found'}</p>
          </div>
        </div>

        <div className="card" style={{ flex: '1 1 300px' }}>
          <h4 style={{ margin: '0 0 12px 0', borderBottom: '1px solid #e2e8f0', paddingBottom: 8 }}>Matched Purchase Order</h4>
          <div className="flex flex-col gap-2" style={{ fontSize: 14 }}>
            {invoice.matched_po ? (
              <>
                <p><strong>PO Number:</strong> {invoice.matched_po.po_number}</p>
                <p><strong>Vendor Name:</strong> {invoice.matched_po.vendor_name}</p>
                <p><strong>Subtotal:</strong> {invoice.matched_po.subtotal?.toLocaleString()}</p>
                <p><strong>Total Amount:</strong> {invoice.matched_po.total_amount?.toLocaleString()}</p>
                <p><strong>Items:</strong> {invoice.matched_po.items?.length || 0} item(s)</p>
              </>
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>No matching PO found in database.</p>
            )}
          </div>
        </div>
      </div>

      <div className="flex gap-4 flex-wrap" style={{ marginBottom: 24 }}>
        {renderContact(ext.bill_to, "Bill To")}
        {renderContact(ext.ship_to, "Ship To")}
      </div>

      <div className="card" style={{ marginBottom: 24, padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 24px', borderBottom: '1px solid #e2e8f0' }}>
          <h4 style={{ margin: 0 }}>Line Items</h4>
        </div>
        {ext.line_items && ext.line_items.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>Description</th>
                <th style={{ textAlign: 'right' }}>Qty</th>
                <th>Unit</th>
                <th style={{ textAlign: 'right' }}>Unit Price</th>
                <th style={{ textAlign: 'right' }}>Total</th>
              </tr>
            </thead>
            <tbody>
              {ext.line_items.map((item, i) => (
                <tr key={i}>
                  <td>{item.description || 'Not found'}</td>
                  <td style={{ textAlign: 'right' }}>{item.quantity !== null && item.quantity !== undefined ? item.quantity : 'Not found'}</td>
                  <td>{item.unit || 'Not found'}</td>
                  <td style={{ textAlign: 'right' }}>{item.unit_price !== null && item.unit_price !== undefined ? item.unit_price.toLocaleString() : 'Not found'}</td>
                  <td style={{ textAlign: 'right' }}>{item.total !== null && item.total !== undefined ? item.total.toLocaleString() : 'Not found'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-muted)' }}>
            No line items found.
          </div>
        )}
      </div>

      <div className="flex gap-4 flex-wrap" style={{ marginBottom: 24 }}>
        <div className="card" style={{ flex: '1 1 300px' }}>
          <h4 style={{ margin: '0 0 12px 0', borderBottom: '1px solid #e2e8f0', paddingBottom: 8 }}>Financial Summary</h4>
          <div className="flex flex-col gap-2" style={{ fontSize: 14 }}>
            <p><strong>Subtotal:</strong> {ext.subtotal !== null && ext.subtotal !== undefined ? ext.subtotal.toLocaleString() : 'Not found'}</p>
            <p><strong>Tax:</strong> {ext.tax !== null && ext.tax !== undefined ? ext.tax.toLocaleString() : 'Not found'}</p>
            <p><strong>Discount:</strong> {ext.discount !== null && ext.discount !== undefined ? ext.discount.toLocaleString() : 'Not found'}</p>
            <p style={{ fontSize: 16, fontWeight: 'bold', marginTop: 8 }}>
              Total Amount: {ext.currency || ''} {ext.total_amount !== null && ext.total_amount !== undefined ? ext.total_amount.toLocaleString() : 'Not found'}
            </p>
          </div>
        </div>

        <div className="card" style={{ flex: '1 1 300px' }}>
          <h4 style={{ margin: '0 0 12px 0', borderBottom: '1px solid #e2e8f0', paddingBottom: 8 }}>Payment Information & Notes</h4>
          <div className="flex flex-col gap-2" style={{ fontSize: 14 }}>
            <p><strong>Payment Terms:</strong> {ext.payment_terms || 'Not found'}</p>
            <p><strong>Notes:</strong> {ext.notes || 'Not found'}</p>
          </div>
        </div>
      </div>

      <div className="card">
        <h4 style={{ margin: '0 0 16px 0' }}>Agent Execution Trace</h4>
        <ul style={{ fontSize: 14, color: 'var(--text-muted)', paddingLeft: 20, margin: 0 }}>
          {invoice.agent_trace?.map((step, i) => (
            <li key={i} style={{ marginBottom: 8 }}>{step}</li>
          ))}
        </ul>
      </div>
    </div>
  )
}
