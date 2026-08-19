import React, { useState } from 'react'
import { Upload, X, FileText } from 'lucide-react'

export default function UploadModal({ isOpen, onClose, onSuccess }) {
  const [activeTab, setActiveTab] = useState('image')
  const [file, setFile] = useState(null)
  const [text, setText] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  if (!isOpen) return null

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0])
    }
  }

  const handleSubmit = async () => {
    setLoading(true)
    setError('')
    
    try {
      let res;
      if (activeTab === 'image' && file) {
        const formData = new FormData()
        formData.append('file', file)
        res = await fetch('http://localhost:8000/invoices/upload', {
          method: 'POST',
          body: formData
        })
      } else if (activeTab === 'text' && text.trim()) {
        res = await fetch('http://localhost:8000/invoices/process', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ raw_text: text })
        })
      } else {
        throw new Error('Please provide a file or text.')
      }

      if (!res.ok) {
        const errData = await res.json()
        throw new Error(errData.detail || 'Upload failed')
      }

      // Success
      setFile(null)
      setText('')
      onSuccess()
      onClose()
      
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-overlay">
      <div className="modal">
        <div className="modal-header flex justify-between align-center">
          <h3>Upload New Invoice</h3>
          <button className="btn-icon" onClick={onClose}><X size={20} /></button>
        </div>
        
        <div className="tabs flex gap-4" style={{ borderBottom: '1px solid #e2e8f0', marginBottom: 20 }}>
          <button 
            className={`tab ${activeTab === 'image' ? 'active' : ''}`}
            onClick={() => setActiveTab('image')}
          >
            Image Upload
          </button>
          <button 
            className={`tab ${activeTab === 'text' ? 'active' : ''}`}
            onClick={() => setActiveTab('text')}
          >
            Paste Text
          </button>
        </div>

        <div className="modal-content">
          {error && <div className="error-message" style={{ color: 'red', marginBottom: 15 }}>{error}</div>}
          
          {activeTab === 'image' ? (
            <div className="upload-dropzone">
              <Upload size={32} color="var(--text-muted)" style={{ margin: '0 auto 10px' }} />
              <p>Drag and drop an image or click to select</p>
              <input type="file" accept="image/*,application/pdf" onChange={handleFileChange} />
              {file && <p style={{ marginTop: 10, fontWeight: 'bold' }}>Selected: {file.name}</p>}
            </div>
          ) : (
            <div className="text-upload">
              <textarea 
                placeholder="Paste invoice text here..." 
                rows={6}
                value={text}
                onChange={(e) => setText(e.target.value)}
                style={{ width: '100%', padding: 10, borderRadius: 6, border: '1px solid #cbd5e1' }}
              />
            </div>
          )}
        </div>

        <div className="modal-footer flex justify-end gap-2" style={{ marginTop: 20 }}>
          <button className="btn" onClick={onClose} disabled={loading}>Cancel</button>
          <button 
            className="btn btn-primary" 
            onClick={handleSubmit}
            disabled={loading || (activeTab === 'image' ? !file : !text.trim())}
          >
            {loading ? 'Processing...' : 'Process Invoice'}
          </button>
        </div>
      </div>
    </div>
  )
}
