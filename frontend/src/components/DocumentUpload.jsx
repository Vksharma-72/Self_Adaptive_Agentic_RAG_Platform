import { useState, useEffect } from 'react'
import { uploadDocument, listDocuments, deleteDocument } from '../lib/api.js'

export function DocumentUpload({ accessToken, onDocumentsChanged }) {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)

  const handleFileChange = (e) => {
    setFile(e.target.files[0])
    setError(null)
  }

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!file) return
    setUploading(true)
    setError(null)
    try {
      await uploadDocument(file, accessToken)
      setFile(null)
      if (onDocumentsChanged) onDocumentsChanged()
    } catch (err) {
      setError(err.message || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="doc-upload">
      <h4 className="doc-upload__title">📎 Upload Document</h4>
      <p className="doc-upload__hint">
        Allowed: PDF, TXT, DOCX · Max 5 MB per file
      </p>
      <form onSubmit={handleUpload} className="doc-upload__form">
        <input
          type="file"
          accept=".pdf,.txt,.docx"
          onChange={handleFileChange}
          disabled={uploading}
          className="doc-upload__input"
        />
        {file && (
          <span className="doc-upload__filename">
            {file.name} ({Math.round(file.size / 1024)} KB)
          </span>
        )}
        <button
          type="submit"
          disabled={!file || uploading}
          className="doc-upload__btn"
        >
          {uploading ? 'Uploading…' : 'Upload'}
        </button>
      </form>
      {error && (
        <div className="doc-upload__error">⚠️ {error}</div>
      )}
    </div>
  )
}

export function DocumentList({ accessToken, onDocumentsChanged }) {
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [refreshKey, setRefreshKey] = useState(0)

  const loadDocuments = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await listDocuments(accessToken)
      setDocuments(data?.documents ?? data ?? [])
    } catch (err) {
      setError(err.message || 'Failed to load documents')
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (doc) => {
    if (!window.confirm(`Delete "${doc.original_filename}"?`)) return
    try {
      await deleteDocument(doc.id, accessToken)
      setDocuments(documents.filter((d) => d.id !== doc.id))
      if (onDocumentsChanged) onDocumentsChanged()
    } catch (err) {
      setError(err.message || 'Delete failed')
    }
  }

  useEffect(() => {
    loadDocuments()
  }, [accessToken, refreshKey])

  if (loading && documents.length === 0) {
    return (
      <div className="doc-list">
        <h4 className="doc-list__title">📚 Your Documents</h4>
        <div className="doc-list__empty">Loading documents…</div>
      </div>
    )
  }

  return (
    <div className="doc-list">
      <div className="doc-list__header">
        <h4 className="doc-list__title">📚 Your Documents</h4>
        <button
          onClick={() => setRefreshKey((k) => k + 1)}
          className="doc-list__refresh"
          title="Refresh"
        >
          ↻
        </button>
      </div>
      {error && <div className="doc-list__error">⚠️ {error}</div>}
      {documents.length === 0 ? (
        <div className="doc-list__empty">No documents uploaded yet.</div>
      ) : (
        <ul className="doc-list__list">
          {documents.map((doc) => (
            <li key={doc.id} className="doc-list__item">
              <div className="doc-list__icon">
                {doc.original_filename.toLowerCase().endsWith('.pdf') ? '📄' : '📝'}
              </div>
              <div className="doc-list__info">
                <div className="doc-list__name">{doc.original_filename}</div>
                <div className="doc-list__meta">
                  {doc.status === 'ready'
                    ? '✅ Ready'
                    : doc.status === 'failed'
                    ? '❌ Failed'
                    : '⏳ Processing'}
                  {doc.chunk_count && ` · ${doc.chunk_count} chunks`}
                </div>
              </div>
              <button
                onClick={() => handleDelete(doc)}
                className="doc-list__delete"
                title="Delete"
              >
                🗑️
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
