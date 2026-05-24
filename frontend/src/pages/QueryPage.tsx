import { useState, useRef, useEffect } from 'react'
import { Send, Loader2, BookOpen, GitBranch, Zap, ChevronDown, ChevronUp } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import { streamQuery, CitedChunk, ReasoningStep } from '../utils/api'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  streaming?: boolean
  citedChunks?: CitedChunk[]
  reasoningSteps?: ReasoningStep[]
  statusMsg?: string
}

const EXAMPLE_QUESTIONS = [
  "What are the termination clauses in the uploaded contracts?",
  "What obligations does the contractor have under the agreement?",
  "Are there any penalty clauses? What are the amounts?",
  "What jurisdiction governs the uploaded agreements?",
]

export default function QueryPage() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [expandedCitations, setExpandedCitations] = useState<Set<string>>(new Set())
  const [expandedReasoning, setExpandedReasoning] = useState<Set<string>>(new Set())
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSubmit = async () => {
    if (!input.trim() || loading) return
    const question = input.trim()
    setInput('')
    setLoading(true)

    const userMsg: Message = {
      id: Date.now() + '_u',
      role: 'user',
      content: question,
    }

    const assistantId = Date.now() + '_a'
    const assistantMsg: Message = {
      id: assistantId,
      role: 'assistant',
      content: '',
      streaming: true,
      statusMsg: 'Initializing...',
      citedChunks: [],
      reasoningSteps: [],
    }

    setMessages(prev => [...prev, userMsg, assistantMsg])

    let fullContent = ''

    try {
      for await (const event of streamQuery(question)) {
        if (event.type === 'status') {
          setMessages(prev =>
            prev.map(m => m.id === assistantId ? { ...m, statusMsg: event.message } : m)
          )
        } else if (event.type === 'reasoning_step') {
          setMessages(prev =>
            prev.map(m =>
              m.id === assistantId
                ? { ...m, reasoningSteps: [...(m.reasoningSteps || []), event] }
                : m
            )
          )
        } else if (event.type === 'answer_chunk') {
          fullContent += event.content
          const captured = fullContent
          setMessages(prev =>
            prev.map(m =>
              m.id === assistantId ? { ...m, content: captured, statusMsg: undefined } : m
            )
          )
        } else if (event.type === 'done') {
          setMessages(prev =>
            prev.map(m =>
              m.id === assistantId
                ? {
                    ...m,
                    streaming: false,
                    citedChunks: event.cited_chunks || [],
                    reasoningSteps: event.reasoning_trace || [],
                    statusMsg: undefined,
                  }
                : m
            )
          )
        }
      }
    } catch (err: any) {
      setMessages(prev =>
        prev.map(m =>
          m.id === assistantId
            ? { ...m, streaming: false, content: `Error: ${err.message}`, statusMsg: undefined }
            : m
        )
      )
    } finally {
      setLoading(false)
    }
  }

  const toggleCitations = (id: string) => {
    setExpandedCitations(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  const toggleReasoning = (id: string) => {
    setExpandedReasoning(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  const hopColor = (depth: number) => {
    if (depth === 0) return 'text-emerald-400 border-emerald-400/30 bg-emerald-400/5'
    if (depth === 1) return 'text-blue-400 border-blue-400/30 bg-blue-400/5'
    return 'text-purple-400 border-purple-400/30 bg-purple-400/5'
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="px-6 py-4 border-b border-ink-700/40 flex-shrink-0">
        <h2 className="font-display text-xl text-ink-100">Legal Query</h2>
        <p className="text-ink-400 text-sm mt-0.5">Multi-hop KG reasoning with verifiable citations</p>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-6">
        {messages.length === 0 && (
          <div className="max-w-2xl mx-auto mt-8">
            <div className="text-center mb-8">
              <p className="font-display text-2xl text-ink-200 mb-2">How can Lex help you today?</p>
              <p className="text-ink-400 text-sm">Upload legal documents first, then ask anything about them</p>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {EXAMPLE_QUESTIONS.map((q, i) => (
                <button
                  key={i}
                  onClick={() => { setInput(q); textareaRef.current?.focus() }}
                  className="text-left p-3 rounded-lg border border-ink-700/50 hover:border-gold-500/30 hover:bg-gold-500/5 transition-all text-sm text-ink-300 hover:text-ink-100"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map(msg => (
          <div key={msg.id} className={`fade-up max-w-4xl ${msg.role === 'user' ? 'ml-auto' : 'mr-auto w-full'}`}>
            {msg.role === 'user' ? (
              <div className="bg-legal-blue/20 border border-legal-blue/30 rounded-2xl rounded-tr-sm px-4 py-3 text-ink-100 max-w-xl ml-auto">
                {msg.content}
              </div>
            ) : (
              <div className="space-y-3">
                {/* Status */}
                {msg.statusMsg && (
                  <div className="flex items-center gap-2 text-gold-400 text-sm">
                    <Loader2 size={14} className="animate-spin" />
                    {msg.statusMsg}
                  </div>
                )}

                {/* Reasoning trace toggle */}
                {(msg.reasoningSteps?.length || 0) > 0 && (
                  <div className="border border-ink-700/40 rounded-lg overflow-hidden">
                    <button
                      onClick={() => toggleReasoning(msg.id)}
                      className="w-full flex items-center gap-2 px-4 py-2.5 text-sm text-ink-300 hover:text-ink-100 bg-ink-800/40 hover:bg-ink-800/60 transition-colors"
                    >
                      <GitBranch size={14} className="text-gold-500" />
                      <span className="font-mono text-xs">Reasoning trace ({msg.reasoningSteps?.length} steps)</span>
                      {expandedReasoning.has(msg.id) ? <ChevronUp size={14} className="ml-auto" /> : <ChevronDown size={14} className="ml-auto" />}
                    </button>
                    {expandedReasoning.has(msg.id) && (
                      <div className="px-4 py-3 space-y-2">
                        {msg.reasoningSteps?.map((step, i) => (
                          <div key={i} className="flex gap-3 text-xs">
                            <span className="flex-shrink-0 w-5 h-5 rounded-full bg-gold-500/10 border border-gold-500/20 flex items-center justify-center text-gold-400 font-mono">{step.step}</span>
                            <div>
                              <p className="text-ink-300">{step.description}</p>
                              {step.entities?.length > 0 && (
                                <div className="flex flex-wrap gap-1 mt-1">
                                  {step.entities.map((e, j) => (
                                    <span key={j} className="px-1.5 py-0.5 bg-ink-700/50 rounded text-ink-400 font-mono">{e}</span>
                                  ))}
                                </div>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Answer */}
                {msg.content && (
                  <div className={`rounded-xl border border-ink-700/40 px-5 py-4 bg-ink-800/20 legal-prose ${msg.streaming ? 'streaming-cursor' : ''}`}>
                    <ReactMarkdown className="text-ink-100 text-sm leading-relaxed">
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                )}

                {/* Citations */}
                {(msg.citedChunks?.length || 0) > 0 && (
                  <div className="border border-ink-700/40 rounded-lg overflow-hidden">
                    <button
                      onClick={() => toggleCitations(msg.id)}
                      className="w-full flex items-center gap-2 px-4 py-2.5 text-sm text-ink-300 hover:text-ink-100 bg-ink-800/40 hover:bg-ink-800/60 transition-colors"
                    >
                      <BookOpen size={14} className="text-gold-500" />
                      <span className="font-mono text-xs">{msg.citedChunks?.length} source citations</span>
                      {expandedCitations.has(msg.id) ? <ChevronUp size={14} className="ml-auto" /> : <ChevronDown size={14} className="ml-auto" />}
                    </button>
                    {expandedCitations.has(msg.id) && (
                      <div className="divide-y divide-ink-700/30">
                        {msg.citedChunks?.map((c, i) => (
                          <div key={i} className="px-4 py-3">
                            <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                              <span className="text-xs font-mono text-gold-400">[{i+1}]</span>
                              <span className="text-xs text-ink-300 font-medium">{c.doc_filename}</span>
                              <span className="text-xs text-ink-500">p. {c.page}</span>
                              <span className={`cite-badge ${hopColor(c.hop_depth)}`}>
                                {c.hop_depth === 0 ? '⚡ direct' : `↗ hop ${c.hop_depth}`}
                              </span>
                              <span className="cite-badge ml-auto">{(c.relevance_score * 100).toFixed(0)}%</span>
                            </div>
                            <p className="text-ink-400 text-xs font-mono leading-relaxed line-clamp-3">{c.text_preview}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="flex-shrink-0 px-6 py-4 border-t border-ink-700/40">
        <div className="max-w-4xl mx-auto flex gap-3 items-end">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmit() } }}
            placeholder="Ask a legal question about your documents..."
            rows={1}
            className="flex-1 bg-ink-800/50 border border-ink-700/50 focus:border-gold-500/50 rounded-xl px-4 py-3 text-ink-100 placeholder-ink-500 resize-none outline-none text-sm transition-colors"
            style={{ minHeight: '46px', maxHeight: '160px' }}
          />
          <button
            onClick={handleSubmit}
            disabled={!input.trim() || loading}
            className="flex-shrink-0 w-11 h-11 rounded-xl flex items-center justify-center transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            style={{ background: 'linear-gradient(135deg, #d4a820, #b08a12)' }}
          >
            {loading ? <Loader2 size={18} className="animate-spin text-ink-900" /> : <Send size={18} className="text-ink-900" />}
          </button>
        </div>
        <p className="text-ink-600 text-xs text-center mt-2">Enter to send · Shift+Enter for new line</p>
      </div>
    </div>
  )
}
