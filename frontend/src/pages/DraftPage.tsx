import { useState } from 'react'
import { PenTool, Loader2, Copy, Check } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import { draftDocument } from '../utils/api'

const DOC_TYPES = [
  'Non-Disclosure Agreement (NDA)',
  'Employment Contract',
  'Service Agreement',
  'Software License Agreement',
  'Lease Agreement',
  'Partnership Agreement',
  'Memorandum of Understanding (MOU)',
  'Settlement Agreement',
  'Power of Attorney',
  'Demand Letter',
  'Legal Notice',
  'Custom...',
]

export default function DraftPage() {
  const [docType, setDocType] = useState(DOC_TYPES[0])
  const [customType, setCustomType] = useState('')
  const [details, setDetails] = useState('')
  const [draft, setDraft] = useState('')
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState(false)

  const effectiveType = docType === 'Custom...' ? customType : docType

  const handleDraft = async () => {
    if (!effectiveType || !details.trim()) return
    setLoading(true)
    setDraft('')
    try {
      const res = await draftDocument(effectiveType, details)
      setDraft(res.data.draft)
    } catch (err: any) {
      setDraft(`Error: ${err.message}`)
    }
    setLoading(false)
  }

  const handleCopy = () => {
    navigator.clipboard.writeText(draft)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="flex h-full overflow-hidden">
      {/* Left panel: inputs */}
      <div className="w-80 flex-shrink-0 border-r border-ink-700/40 flex flex-col overflow-y-auto">
        <div className="px-5 py-4 border-b border-ink-700/40">
          <h2 className="font-display text-xl text-ink-100">Draft Document</h2>
          <p className="text-ink-400 text-sm mt-0.5">AI-generated legal documents</p>
        </div>

        <div className="flex-1 px-5 py-5 space-y-5">
          {/* Document type */}
          <div>
            <label className="text-ink-300 text-xs font-medium uppercase tracking-wider block mb-2">Document Type</label>
            <select
              value={docType}
              onChange={e => setDocType(e.target.value)}
              className="w-full bg-ink-800/50 border border-ink-700/50 focus:border-gold-500/50 rounded-lg px-3 py-2.5 text-ink-100 text-sm outline-none"
            >
              {DOC_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>

          {docType === 'Custom...' && (
            <div>
              <label className="text-ink-300 text-xs font-medium uppercase tracking-wider block mb-2">Custom Type</label>
              <input
                value={customType}
                onChange={e => setCustomType(e.target.value)}
                placeholder="e.g. Joint Venture Agreement"
                className="w-full bg-ink-800/50 border border-ink-700/50 focus:border-gold-500/50 rounded-lg px-3 py-2.5 text-ink-100 text-sm outline-none placeholder-ink-500"
              />
            </div>
          )}

          {/* Details */}
          <div>
            <label className="text-ink-300 text-xs font-medium uppercase tracking-wider block mb-2">Key Details</label>
            <textarea
              value={details}
              onChange={e => setDetails(e.target.value)}
              placeholder={`Provide the details for your document. For example:\n\nParty 1: Acme Corp (Disclosing Party)\nParty 2: Beta Ltd (Receiving Party)\nPurpose: Evaluation of software product\nDuration: 2 years\nGoverning Law: India`}
              rows={12}
              className="w-full bg-ink-800/50 border border-ink-700/50 focus:border-gold-500/50 rounded-lg px-3 py-3 text-ink-100 text-sm outline-none resize-none placeholder-ink-500"
            />
          </div>

          <button
            onClick={handleDraft}
            disabled={!effectiveType || !details.trim() || loading}
            className="w-full flex items-center justify-center gap-2 py-3 rounded-xl font-medium text-sm transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            style={{ background: 'linear-gradient(135deg, #d4a820, #b08a12)', color: '#0d0d0b' }}
          >
            {loading ? (
              <><Loader2 size={16} className="animate-spin" /> Drafting...</>
            ) : (
              <><PenTool size={16} /> Generate Draft</>
            )}
          </button>
        </div>
      </div>

      {/* Right panel: draft output */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {draft ? (
          <>
            <div className="flex-shrink-0 px-5 py-3 border-b border-ink-700/40 flex items-center justify-between">
              <span className="text-ink-300 text-sm font-medium">{effectiveType}</span>
              <button
                onClick={handleCopy}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs hover:bg-ink-800 text-ink-400 hover:text-ink-200 transition-colors"
              >
                {copied ? <><Check size={13} className="text-emerald-400" /> Copied</> : <><Copy size={13} /> Copy</>}
              </button>
            </div>
            <div className="flex-1 overflow-y-auto px-6 py-5">
              <div className="max-w-3xl mx-auto legal-prose">
                <ReactMarkdown className="text-ink-200 text-sm leading-relaxed">{draft}</ReactMarkdown>
              </div>
            </div>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center text-center">
            <div>
              <PenTool size={40} className="mx-auto mb-3 text-ink-600" />
              <p className="text-ink-400 font-display text-lg">Your draft will appear here</p>
              <p className="text-ink-600 text-sm mt-1">Fill in the details and click Generate Draft</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
