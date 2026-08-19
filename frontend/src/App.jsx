import React from 'react'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import { LayoutDashboard } from 'lucide-react'
import Dashboard from './components/Dashboard'
import InvoiceDetail from './components/InvoiceDetail'
import './App.css'

function App() {
  return (
    <BrowserRouter>
      <div className="app-container">
        <aside className="sidebar">
          <div className="logo">
            <div className="logo-icon"></div>
            <h2>FinanceOS</h2>
          </div>
          <nav>
            <Link to="/" className="nav-item">
              <LayoutDashboard size={20} />
              <span>Dashboard</span>
            </Link>
          </nav>
        </aside>
        
        <main className="main-content">
          <header className="topbar">
            <h2>Invoice Processing & Exception Handling</h2>
          </header>
          
          <div className="content-area">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/invoice/:id" element={<InvoiceDetail />} />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  )
}

export default App
