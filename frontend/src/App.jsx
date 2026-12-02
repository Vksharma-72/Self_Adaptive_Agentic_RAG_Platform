import { useEffect, useState } from 'react'
import { supabase } from './lib/supabase.js'
import {
  askQuestion,
  createConversation,
  listConversations,
  getMessages,
  deleteConversation,
  uploadDocument,
  listDocuments,
  deleteDocument,
} from './lib/api.js'
import { Chat } from './components/Chat'
import { Login } from './components/Login'
import { DocumentUpload } from './components/DocumentUpload'
import { DocumentList } from './components/DocumentUpload'
import { WebSearchToggle } from './components/WebSearchToggle'
import { useAuth } from './lib/auth'

function App() {
  const { user, loading } = useAuth()
  const [session, setSession] = useState(null)
  const [page, setPage] = useState(
    loading ? 'loading' : !session ? 'login' : 'chat'
  )
  const [conversations, setConversations] = useState([])
  const [activeConversation, setActiveConversation] = useState(null)
  const [newTitle, setNewTitle] = useState('')
  const [error, setError] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [webSearchEnabled, setWebSearchEnabled] = useState(true)

  // Initialize Supabase session and listen for auth changes.
  useEffect(() => {
    let mounted = true
    supabase.auth.getSession().then(({ data }) => {
      if (mounted) setSession(data.session ?? null)
    })
    const { data: subscription } = supabase.auth.onAuthStateChange((_event, sess) => {
      setSession(sess ?? null)
    })
    return () => {
      mounted = false
      subscription.unsubscribe?.()
    }
  }, [])

  useEffect(() => {
    if (loading) return
    setPage(!session ? 'login' : 'chat')
  }, [session, loading])

  // Load conversations when the sidebar is opened or a conversation is selected.
  // We do NOT auto-fetch on session change to avoid crashing on 401 when
  // backend auth env vars are not yet configured on Render.
  const loadConversations = async () => {
    if (!session?.access_token) return
    try {
      const convs = await listConversations(session.access_token)
      setConversations(convs ?? [])
    } catch (e) {
      // On 401 or any auth failure, clear session and go to login
      setSession(null)
      setPage('login')
    }
  }

  useEffect(() => {
    if (loading) return
    setPage(!session ? 'login' : 'chat')
  }, [session, loading])

  if (page === 'loading') {
    return (
      <div className="loading">
        <div className="loading__spinner" />
        <p>Initializing Secure RAG...</p>
      </div>
    )
  }

  if (page === 'login') {
    return (
      <Login
        onLogin={(userData, sess) => {
          setSession(sess ?? null)
          setPage('chat')
        }}
        onSignup={(userData, sess) => {
          setSession(sess ?? null)
          setPage('chat')
        }}
      />
    )
  }

  const handleSend = async (q) => {
    if (!q.trim() || !activeConversation) return
    setError(null)
    try {
      const result = await askQuestion(
        q,
        activeConversation,
        session?.access_token,
        webSearchEnabled
      )
      setNewTitle('')
      // Refresh messages so the new assistant message appears
      await getMessages(activeConversation, session?.access_token).then(() => {})
    } catch (e) {
      setError(e.message)
    }
  }

  const handleNewConversation = async () => {
    const title = newTitle.trim() || 'New conversation'
    setNewTitle('')
    setError(null)
    try {
      const conv = await createConversation(title, session?.access_token)
      const convId = conv?.id
      if (!convId) throw new Error('No conversation id returned')
      setActiveConversation(convId)
      // Refresh the list so the new conversation appears in the sidebar.
      await loadConversations()
    } catch (e) {
      setError(e.message)
      setActiveConversation(null)
    }
  }

  const handleDelete = async (id) => {
    if (window.confirm('Delete this conversation?')) {
      try {
        await deleteConversation(id, session?.access_token)
      } catch (e) {
        setError(e.message)
      }
      setConversations(conversations.filter((c) => c.id !== id))
      if (activeConversation === id) setActiveConversation(null)
      setSidebarOpen(false)
    }
  }

  const handleDocumentRefresh = () => {
    // Triggered when documents change; parent re-renders DocumentList via key
  }

  const handleSignOut = async () => {
    try {
      await supabase.auth.signOut()
    } finally {
      setSession(null)
      setActiveConversation(null)
      setConversations([])
      setPage('login')
    }
  }

  return (
    <div className="app">
      <header className="app__header">
        <div className="app__brand">
          <div className="app__logo">RAG</div>
          <div className="app__title">
            Self+Web <span>RAG</span>
          </div>
        </div>
        <div className="app__actions">
          <WebSearchToggle
            enabled={webSearchEnabled}
            onChange={setWebSearchEnabled}
          />
          <button
            className="sidebar__toggle"
            onClick={() => setSidebarOpen(!sidebarOpen)}
            aria-label="Toggle sidebar"
          >
            ☰
          </button>
          {user ? (
            <button
              className="login__btn"
              onClick={handleSignOut}
              style={{ padding: '0.5rem 1rem', fontSize: '0.875rem', margin: 0 }}
            >
              Sign out
            </button>
          ) : (
            <button
              className="login__btn"
              onClick={() => setPage('login')}
              style={{ padding: '0.5rem 1rem', fontSize: '0.875rem', margin: 0 }}
            >
              Sign in
            </button>
          )}
        </div>
      </header>

      {sidebarOpen && <div className="backdrop" onClick={() => setSidebarOpen(false)} />}

      <div className="app__main">
        <aside
          className={`sidebar ${sidebarOpen ? 'sidebar--open' : ''}`}
        >
          <div className="sidebar__header">
            <div className="sidebar__title">Conversations</div>
            <button
              className="sidebar__toggle"
              onClick={() => {
                setSidebarOpen((prev) => {
                  const next = !prev
                  if (next) loadConversations()
                  return next
                })
              }}
              aria-label={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
            >
              {sidebarOpen ? '✕' : '☰'}
            </button>
          </div>

          {conversations.length === 0 ? (
            <div className="sidebar__empty">
              No conversations yet. Start a new chat below.
            </div>
          ) : (
            <div className="sidebar__list">
              <ul>
                {conversations.map((conv) => (
                  <li
                    key={conv.id}
                    className={`sidebar__item ${
                      activeConversation === conv.id ? 'sidebar__item--active' : ''
                    }`}
                    onClick={() => {
                      setActiveConversation(conv.id)
                      setSidebarOpen(false)
                    }}
                  >
                    <div className="sidebar__icon">💬</div>
                    <div className="sidebar__item-info">
                      <div className="sidebar__item-title">
                        {conv.title || 'Untitled'}
                      </div>
                      <div className="sidebar__item-date">
                        {new Date(conv.created_at).toLocaleDateString()}
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="new-conv">
            <div className="new-conv__wrapper">
              <input
                className="new-conv__input"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="New conversation title"
                maxLength={60}
              />
              <button
                className="new-conv__btn"
                onClick={handleNewConversation}
                disabled={!newTitle.trim()}
              >
                Start
              </button>
            </div>
          </div>

          <div className="documents-section">
            <DocumentUpload
              accessToken={session?.access_token}
              onDocumentsChanged={handleDocumentRefresh}
            />
            <DocumentList
              accessToken={session?.access_token}
              onDocumentsChanged={handleDocumentRefresh}
            />
          </div>
        </aside>

        <main className="chat-area">
          <div className="chat__header">
            <div className="chat__title">
              {activeConversation
                ? `Conversation ${activeConversation.slice(0, 8)}...`
                : 'Select or start a conversation'}
            </div>
          </div>

          <div className="chat__messages">
            {activeConversation ? (
              <Chat
                conversationId={activeConversation}
                onSend={handleSend}
                loading={false}
                error={error}
              />
            ) : (
              <div className="chat__empty">
                <div className="chat__empty-icon">🤖</div>
                <h3>Welcome to Self+Web RAG</h3>
                <p>
                  Start a new conversation to ask questions. The agent can answer
                  from your uploaded documents or fall back to web search when
                  needed.
                </p>
              </div>
            )}
          </div>

          {activeConversation && (
            <div className="chat__input-area">
              <div className="input__wrapper">
                <textarea
                  className="input__textarea"
                  placeholder="Ask a question..."
                  rows={1}
                  maxLength={2000}
                  disabled={!activeConversation}
                />
                <button
                  className="input__send"
                  disabled={!activeConversation}
                  aria-label="Send"
                >
                  ▶
                </button>
              </div>
            </div>
          )}
        </main>
      </div>

      {error && (
        <div className="chat__error">
          ⚠️ {error}
          <button
            className="chat__error-btn"
            onClick={() => setError(null)}
          >
            Dismiss
          </button>
        </div>
      )}
    </div>
  )
}

export default App
