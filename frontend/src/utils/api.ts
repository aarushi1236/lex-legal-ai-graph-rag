import axios from 'axios'

const BASE = '/api/v1'

export const api = axios.create({ baseURL: BASE })

// ─── Documents ───────────────────────────────────────────
export const uploadDocument = (file: File, onProgress?: (p: number) => void) => {
  const form = new FormData()
  form.append('file', file)
  return api.post<{ doc_id: string; filename: string; status: string; message: string }>(
    '/documents/upload',
    form,
    {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: e => onProgress?.(Math.round((e.loaded * 100) / (e.total || 1))),
    }
  )
}

export const pollIngestionStatus = (placeholderId: string) =>
  api.get(`/documents/status/${placeholderId}`)

export const listDocuments = () =>
  api.get<Document[]>('/documents/')

export const deleteDocument = (docId: string) =>
  api.delete(`/documents/${docId}`)

// ─── Query ────────────────────────────────────────────────
export const queryDocuments = (question: string) =>
  api.post('/query/', { question, stream: false })

export const draftDocument = (doc_type: string, details: string) =>
  api.post('/query/draft', { doc_type, details })

// ─── System ──────────────────────────────────────────────
export const getHealth = () => api.get('/health')
export const getModels = () => api.get<{ models: string[] }>('/models')

// ─── Streaming SSE helper ─────────────────────────────────
export async function* streamQuery(question: string): AsyncGenerator<any> {
  const resp = await fetch(`${BASE}/query/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })

  if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
  if (!resp.body) return

  const reader = resp.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try { yield JSON.parse(line.slice(6)) } catch { /* skip */ }
      }
    }
  }
}

// ─── Types ───────────────────────────────────────────────
export interface Document {
  id: string
  filename: string
  doc_type: string
  chunk_count: number
  created_at: string
}

export interface CitedChunk {
  chunk_id: string
  doc_filename: string
  page: number
  text_preview: string
  relevance_score: number
  hop_depth: number
}

export interface ReasoningStep {
  step: number
  description: string
  entities: string[]
}
