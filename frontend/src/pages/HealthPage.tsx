import { useState, useEffect } from 'react'
import { Activity, Database, Cpu, RefreshCw, CheckCircle, XCircle } from 'lucide-react'
import { getHealth, getModels } from '../utils/api'

export default function HealthPage() {
  const [health, setHealth] = useState<any>(null)
  const [models, setModels] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const fetchAll = async () => {
    setLoading(true)
    setError('')
    try {
      const [hRes, mRes] = await Promise.all([getHealth(), getModels()])
      setHealth(hRes.data)
      setModels(mRes.data.models)
    } catch (e: any) {
      setError(e.message)
    }
    setLoading(false)
  }

  useEffect(() => { fetchAll() }, [])

  const stats = health?.graph_stats || {}

  return (
    <div className="flex flex-col h-full overflow-y-auto">
      <div className="px-6 py-4 border-b border-ink-700/40 flex items-center justify-between">
        <div>
          <h2 className="font-display text-xl text-ink-100">System Status</h2>
          <p className="text-ink-400 text-sm mt-0.5">Backend health & graph statistics</p>
        </div>
        <button onClick={fetchAll} disabled={loading}
                className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm hover:bg-ink-800 text-ink-400 hover:text-ink-200 transition-colors disabled:opacity-50">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      <div className="flex-1 px-6 py-6 space-y-6 max-w-3xl">
        {error && (
          <div className="border border-rose-400/30 bg-rose-400/5 rounded-lg px-4 py-3 text-rose-400 text-sm flex items-center gap-2">
            <XCircle size={16} /> Backend unreachable: {error}
          </div>
        )}

        {/* Service status */}
        <div>
          <h3 className="text-ink-300 text-xs font-medium uppercase tracking-wider mb-3">Services</h3>
          <div className="grid grid-cols-2 gap-3">
            {[
              { label: 'FastAPI Backend', status: health ? 'healthy' : 'unknown', icon: <Activity size={18} /> },
              { label: 'Ollama LLM',      status: health?.ollama,                  icon: <Cpu size={18} /> },
              { label: 'Neo4j Graph DB',  status: health?.neo4j,                   icon: <Database size={18} /> },
            ].map(svc => (
              <div key={svc.label} className="border border-ink-700/40 rounded-xl px-4 py-4 flex items-center gap-3">
                <span className={svc.status === 'connected' || svc.status === 'healthy' ? 'text-emerald-400' : 'text-ink-500'}>
                  {svc.icon}
                </span>
                <div>
                  <p className="text-ink-200 text-sm font-medium">{svc.label}</p>
                  <p className={`text-xs font-mono ${svc.status === 'connected' || svc.status === 'healthy' ? 'text-emerald-400' : 'text-ink-500'}`}>
                    {svc.status || 'unknown'}
                  </p>
                </div>
                {(svc.status === 'connected' || svc.status === 'healthy') ? (
                  <CheckCircle size={14} className="ml-auto text-emerald-400" />
                ) : (
                  <XCircle size={14} className="ml-auto text-ink-500" />
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Graph stats */}
        <div>
          <h3 className="text-ink-300 text-xs font-medium uppercase tracking-wider mb-3">Knowledge Graph</h3>
          <div className="grid grid-cols-4 gap-3">
            {[
              { label: 'Documents', value: stats.docs ?? '—' },
              { label: 'Chunks',    value: stats.chunks ?? '—' },
              { label: 'Entities',  value: stats.entities ?? '—' },
              { label: 'Relations', value: stats.rels ?? '—' },
            ].map(stat => (
              <div key={stat.label} className="border border-ink-700/40 rounded-xl px-4 py-4 text-center">
                <p className="font-display text-3xl text-gold-400">{stat.value}</p>
                <p className="text-ink-400 text-xs mt-1">{stat.label}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Available models */}
        {models.length > 0 && (
          <div>
            <h3 className="text-ink-300 text-xs font-medium uppercase tracking-wider mb-3">Ollama Models Available</h3>
            <div className="flex flex-wrap gap-2">
              {models.map(m => (
                <span key={m} className="px-3 py-1.5 bg-ink-800/50 border border-ink-700/40 rounded-lg text-ink-300 text-xs font-mono">{m}</span>
              ))}
            </div>
          </div>
        )}

        {/* Configuration guide */}
        <div>
          <h3 className="text-ink-300 text-xs font-medium uppercase tracking-wider mb-3">Quick Setup</h3>
          <div className="border border-ink-700/40 rounded-xl p-5 space-y-3 font-mono text-xs">
            {[
              ['# 1. Start Neo4j (Docker)', 'docker run -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/password neo4j:latest'],
              ['# 2. Start Ollama + pull models', 'ollama pull llama3 && ollama pull nomic-embed-text'],
              ['# 3. Install backend', 'cd backend && pip install -r requirements.txt && cp .env.example .env'],
              ['# 4. Start backend', 'uvicorn main:app --reload'],
              ['# 5. Start frontend', 'cd frontend && npm install && npm run dev'],
            ].map(([comment, cmd]) => (
              <div key={cmd}>
                <p className="text-ink-600">{comment}</p>
                <p className="text-gold-400 mt-0.5">{cmd}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
