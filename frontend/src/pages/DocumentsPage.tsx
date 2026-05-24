import { useState, useEffect, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, Trash2, Loader2, CheckCircle, XCircle, RefreshCw, ChevronRight } from 'lucide-react'
import { uploadDocument, listDocuments, deleteDocument, pollIngestionStatus, Document } from '../utils/api'

interface UploadTask {
  file: File
  placeholderId: string
  progress: number
  status: 'uploading' | 'processing' | 'completed' | 'failed'
  message: string
}

const DOC_TYPE_COLORS: Record<string, string> = {
  contract:    'bg-blue-400/10 text-blue-400 border-blue-400/20',
  case_law:    'bg-purple-400/10 text-purple-400 border-purple-400/20',
  statute:     'bg-amber-400/10 text-amber-400 border-amber-400/20',
  brief:       'bg-rose-400/10 text-rose-400 border-rose-400/20',
  other:       'bg-ink-400/10 text-ink-400 border-ink-400/20',
}

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [tasks, setTasks] = useState<UploadTask[]>([])
  const [loading, setLoading] = useState(false)

  const fetchDocs = async () => {
    setLoading(true)
    try {
      const res = await listDocuments()
      setDocuments(res.data)
    } catch (e) { /* ignore */ }
    setLoading(false)
  }

  useEffect(() => { fetchDocs() }, [])

  const onDrop = useCallback(async (files: File[]) => {
    for (const file of files) {
      const task: UploadTask = {
        file,
        placeholderId: '',
        progress: 0,
        status: 'uploading',
        message: 'Uploading...',
      }
      const taskId = Date.now() + '_' + file.name
      setTasks(prev => [...prev, { ...task, placeholderId: taskId }])

      try {
        const res = await uploadDocument(file, p => {
          setTasks(prev => prev.map(t => t.placeholderId === taskId ? { ...t, progress: p } : t))
        })
        const { doc_id } = res.data
        setTasks(prev => prev.map(t => t.placeholderId === taskId
          ? { ...t, placeholderId: doc_id, status: 'processing', message: 'Processing...', progress: 100 }
          : t
        ))

        // Poll status
        pollStatus(doc_id)
      } catch (err: any) {
        setTasks(prev => prev.map(t => t.placeholderId === taskId
          ? { ...t, status: 'failed', message: err.message }
          : t
        ))
      }
    }
  }, [])

  const pollStatus = async (placeholderId: string) => {
    const interval = setInterval(async () => {
      try {
        const res = await pollIngestionStatus(placeholderId)
        const data = res.data
        setTasks(prev => prev.map(t => t.placeholderId === placeholderId
          ? { ...t, status: data.status, message: data.message }
          : t
        ))
        if (data.status === 'completed' || data.status === 'failed') {
          clearInterval(interval)
          if (data.status === 'completed') fetchDocs()
        }
      } catch { clearInterval(interval) }
    }, 2000)
  }

  const handleDelete = async (docId: string) => {
    if (!confirm('Delete this document and all its graph data?')) return
    await deleteDocument(docId)
    fetchDocs()
  }

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'], 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'], 'text/plain': ['.txt'] },
    maxSize: 50 * 1024 * 1024,
  })

  return (
    <div className="flex flex-col h-full overflow-y-auto">
      <div className="px-6 py-4 border-b border-ink-700/40 flex items-center justify-between">
        <div>
          <h2 className="font-display text-xl text-ink-100">Document Library</h2>
          <p className="text-ink-400 text-sm mt-0.5">Upload legal documents to build your knowledge graph</p>
        </div>
        <button onClick={fetchDocs} className="p-2 rounded-lg hover:bg-ink-800 text-ink-400 hover:text-ink-200 transition-colors">
          <RefreshCw size={16} />
        </button>
      </div>

      <div className="flex-1 px-6 py-6 space-y-6">
        {/* Drop zone */}
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all ${
            isDragActive
              ? 'border-gold-500/60 bg-gold-500/5'
              : 'border-ink-700/50 hover:border-ink-600/60 hover:bg-ink-800/20'
          }`}
        >
          <input {...getInputProps()} />
          <Upload size={32} className="mx-auto mb-3 text-ink-400" />
          <p className="text-ink-200 font-medium">Drop legal documents here</p>
          <p className="text-ink-500 text-sm mt-1">PDF, DOCX, TXT · up to 50MB</p>
          <button className="mt-4 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                  style={{ background: 'rgba(212,168,32,0.1)', color: '#d4a820', border: '1px solid rgba(212,168,32,0.2)' }}>
            Browse Files
          </button>
        </div>

        {/* Upload tasks */}
        {tasks.length > 0 && (
          <div className="space-y-2">
            <h3 className="text-ink-300 text-sm font-medium">Processing</h3>
            {tasks.map(task => (
              <div key={task.placeholderId} className="border border-ink-700/40 rounded-lg px-4 py-3 flex items-center gap-3">
                {task.status === 'uploading' && <Loader2 size={16} className="animate-spin text-gold-400" />}
                {task.status === 'processing' && <Loader2 size={16} className="animate-spin text-blue-400" />}
                {task.status === 'completed' && <CheckCircle size={16} className="text-emerald-400" />}
                {task.status === 'failed' && <XCircle size={16} className="text-rose-400" />}
                <div className="flex-1 min-w-0">
                  <p className="text-ink-200 text-sm truncate">{task.file.name}</p>
                  <p className="text-ink-500 text-xs">{task.message}</p>
                  {task.status === 'uploading' && (
                    <div className="mt-1.5 h-1 bg-ink-700 rounded-full">
                      <div className="h-full bg-gold-500 rounded-full transition-all" style={{ width: `${task.progress}%` }} />
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Document list */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-ink-300 text-sm font-medium">Knowledge Graph ({documents.length} documents)</h3>
            {loading && <Loader2 size={14} className="animate-spin text-ink-500" />}
          </div>

          {documents.length === 0 && !loading && (
            <div className="text-center py-12 text-ink-500">
              <FileText size={32} className="mx-auto mb-2 opacity-50" />
              <p className="text-sm">No documents yet. Upload some to get started.</p>
            </div>
          )}

          <div className="space-y-2">
            {documents.map(doc => (
              <div key={doc.id} className="border border-ink-700/40 rounded-lg px-4 py-3 flex items-center gap-3 hover:bg-ink-800/20 transition-colors group">
                <FileText size={18} className="text-gold-500/60 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="text-ink-200 text-sm font-medium truncate">{doc.filename}</p>
                    <span className={`text-xs px-2 py-0.5 rounded border flex-shrink-0 font-mono ${DOC_TYPE_COLORS[doc.doc_type] || DOC_TYPE_COLORS.other}`}>
                      {doc.doc_type}
                    </span>
                  </div>
                  <p className="text-ink-500 text-xs mt-0.5">
                    {doc.chunk_count} chunks · {doc.created_at?.split('T')[0] || 'N/A'}
                  </p>
                </div>
                <button
                  onClick={() => handleDelete(doc.id)}
                  className="opacity-0 group-hover:opacity-100 p-1.5 rounded-lg hover:bg-rose-400/10 text-ink-500 hover:text-rose-400 transition-all"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
