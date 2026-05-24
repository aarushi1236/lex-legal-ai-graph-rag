import { useState } from 'react'
import { Scale, FileText, MessageSquare, PenTool, Activity, ChevronRight } from 'lucide-react'
import QueryPage from './pages/QueryPage'
import DocumentsPage from './pages/DocumentsPage'
import DraftPage from './pages/DraftPage'
import HealthPage from './pages/HealthPage'

type Tab = 'query' | 'documents' | 'draft' | 'health'

export default function App() {
  const [tab, setTab] = useState<Tab>('query')

  const navItems: { id: Tab; label: string; icon: React.ReactNode; badge?: string }[] = [
    { id: 'query',     label: 'Legal Query',   icon: <MessageSquare size={18} /> },
    { id: 'documents', label: 'Documents',     icon: <FileText size={18} /> },
    { id: 'draft',     label: 'Draft',         icon: <PenTool size={18} /> },
    { id: 'health',    label: 'System',        icon: <Activity size={18} /> },
  ]

  return (
    <div className="flex h-screen bg-ink-900 overflow-hidden">
      {/* Sidebar */}
      <aside className="w-60 flex-shrink-0 border-r border-ink-700/40 flex flex-col"
             style={{ background: 'linear-gradient(180deg, #111110 0%, #0d0d0b 100%)' }}>
        {/* Logo */}
        <div className="px-6 py-6 border-b border-ink-700/40">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg flex items-center justify-center"
                 style={{ background: 'linear-gradient(135deg, #1a3a5c, #0d0d0b)', border: '1px solid rgba(212,168,32,0.4)' }}>
              <Scale size={18} className="text-gold-400" />
            </div>
            <div>
              <h1 className="font-display font-bold text-lg gold-shimmer leading-none">Lex</h1>
              <p className="text-ink-300 text-xs mt-0.5 font-body">Legal AI Assistant</p>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map(item => (
            <button
              key={item.id}
              onClick={() => setTab(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-body transition-all duration-150 group ${
                tab === item.id
                  ? 'bg-gold-500/10 text-gold-400 border border-gold-500/20'
                  : 'text-ink-300 hover:text-ink-100 hover:bg-ink-800/50'
              }`}
            >
              <span className={tab === item.id ? 'text-gold-400' : 'text-ink-400 group-hover:text-ink-300'}>
                {item.icon}
              </span>
              <span className="flex-1 text-left">{item.label}</span>
              {tab === item.id && <ChevronRight size={14} className="text-gold-500/60" />}
            </button>
          ))}
        </nav>

        {/* Footer */}
        <div className="px-5 py-4 border-t border-ink-700/40">
          <p className="text-ink-500 text-xs font-mono">v1.0.0 · Ollama + Neo4j</p>
          <p className="text-ink-600 text-xs mt-1">Fully local · No data leaves</p>
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-hidden flex flex-col">
        {tab === 'query'     && <QueryPage />}
        {tab === 'documents' && <DocumentsPage />}
        {tab === 'draft'     && <DraftPage />}
        {tab === 'health'    && <HealthPage />}
      </main>
    </div>
  )
}
