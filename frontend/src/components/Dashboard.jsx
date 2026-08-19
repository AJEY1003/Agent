import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { FileText, CheckCircle, Plus } from 'lucide-react'
import UploadModal from './UploadModal'

export default function Dashboard() {
  const [pending, setPending] = useState([])
  const [loading, setLoading] = useState(true)
  const [isModalOpen, setIsModalOpen] = useState(false)

  useEffect(() => {
    fetchPending()
  }, [])

  const fetchPending = async () => {
    try {
      const res = await fetch('http://localhost:8000/reviews/pending')
      if (res.ok) {
        const data = await res.json()
        setPending(data.invoices)
      }
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  const getStatusBadge = (decision, risk) => {
    if (decision === 'AUTO_APPROVE') return <span className="badge badge-approved">Auto Approved</span>
    if (decision === 'REJECT') return <span className="badge badge-rejected">Rejected</span>
    if (decision === 'HUMAN_REVIEW') return <span className={`badge badge-${risk?.toLowerCase() || 'pending'}`}>Review Required</span>
    return <span className="badge badge-pending">Pending</span>
  }

  return (
    <div>
      <div className="flex justify-between align-center" style={{ marginBottom: 24 }}>
        <h3>All Processed Invoices ({pending.length})</h3>
        <div className="flex gap-2">
          <button className="btn" onClick={fetchPending}>Refresh</button>
          <button className="btn btn-primary flex align-center gap-2" onClick={() => setIsModalOpen(true)}>
            <Plus size={16} /> New Invoice
          </button>
        </div>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: 24, textAlign: 'center' }}>Loading queue...</div>
        ) : pending.length === 0 ? (
          <div style={{ padding: 48, textAlign: 'center', color: 'var(--text-muted)' }}>
            <CheckCircle size={48} style={{ margin: '0 auto 16px', opacity: 0.5 }} />
            <p>You're all caught up! No invoices require human review.</p>
          </div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Invoice ID</th>
                <th>Vendor</th>
                <th>Total Amount</th>
                <th>Risk Level</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {pending.map((inv) => (
                <tr key={inv.invoice_id}>
                  <td>
                    <div className="flex align-center gap-2">
                      <FileText size={16} color="var(--text-muted)" />
                      <strong>{inv.invoice_id}</strong>
                    </div>
                  </td>
                  <td>{inv.extracted_data?.vendor_name || 'Unknown'}</td>
                  <td>{inv.extracted_data?.total_amount ? `₹${inv.extracted_data.total_amount.toLocaleString()}` : '-'}</td>
                  <td>
                    <span className={`badge badge-${inv.risk_level?.toLowerCase()}`}>{inv.risk_level}</span>
                  </td>
                  <td>{getStatusBadge(inv.decision, inv.risk_level)}</td>
                  <td>
                    <Link to={`/invoice/${inv.invoice_id}`} className="btn" style={{ textDecoration: 'none' }}>
                      Review
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <UploadModal 
        isOpen={isModalOpen} 
        onClose={() => setIsModalOpen(false)} 
        onSuccess={fetchPending}
      />
    </div>
  )
}
