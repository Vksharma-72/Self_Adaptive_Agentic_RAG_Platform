import { useEffect, useState } from 'react'
import { useAuth } from './lib/auth'
import { askQuestion, listConversations, getMessages, deleteConversation } from './lib/api'
import { Chat } from './components/Chat'
import { Sidebar } from './components/Sidebar'
import { Login } from './components/Login'

function App() {
  const { user, session, loading } = useAuth()
  const [page, setPage] = useState(loading ? 'loading' : !session ? 'login' : 'chat')
  const [conversations, setConversations] = useState([])
  const [activeConversation, setActiveConversation] = useState(null)
  const [newTitle, setNewTitle] = useState('')
  const [input, setInput] = useState('')
  const [loadingRag, setLoadingRag] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (loading) return
    setPage(!session ? 'login' : 'chat')
  }, [session, loading])

  if (page === 'loading') return (
    <div className="loading">
      <h2>Loading...</h2>
      <p>Initializing Supabase authentication...</p>
    </div>
  )

  if (page === 'login') return <Login onLogin={async (creds) => { 
    const { error } = await supabase.auth.signInWithPassword(creds)
    if (error) throw error
    setSession(creds ? { user: creds.user, session: creds.session } : null)
  }} onSignup={async (creds) => { 
    const { error } = await supabase.auth.signUp(creds)
    if (error) throw error
  }} />

  useEffect(() => {
    if (!activeConversation) return
    listConversations().then(convs => setConversations(convs))
  }, [activeConversation])

  const handleSend = async (q) => {
    if (!q.trim() || !activeConversation) return
    setLoadingRag(true)
    setError(null)
    try {
      const result = await askQuestion(q, activeConversation.id)
      setInput('')
      if (!newTitle) setNewTitle(q.substring(0, 60))
    } catch (e) {
      setError(e.message)
    }
    setLoadingRag(false)
  }

  const handleNewConversation = async () => {
    const title = newTitle || 'New conversation'
    const conv = { id: Date.now().toString(), title, created_at: new Date().toISOString() }
    setConversations([conv, ...conversations])
    setActiveConversation(conv.id)
    setNewTitle('')
  }

  const handleDelete = async (id) => {
    if (confirm('Delete this conversation?')) {
      setConversations(conversations.filter(c => c.id !== id))
      if (activeConversation?.id === id) setActiveConversation(null)
    }
  }

  return (
    <div className="app">
      <header>
        <h1>Self+Web RAG</h1>
        {user ? (
          <button onClick={() => supabase.auth.signOut()}>Sign out</button>
        ) : (
          <button onClick={() => setPage('login')}>Sign in</button>
        )}
      </header>

      <div className="main">
        {page === 'chat' && (
          <div className="chat-area">
            <Sidebar
              conversations={conversations}
              activeId={activeConversation?.id}
              onSelect={id => setActiveConversation(id)}
              onDelete={handleDelete}
            />
            <Chat
              conversationId={activeConversation?.id}
              onSend={handleSend}
              onInputChange={setInput}
              loading={loadingRag}
              error={error}
            />
          </div>
        )}

        {page === 'login' && (
          <Login onLogin={async (creds) => { 
            const { error } = await supabase.auth.signInWithPassword(creds)
            if (error) throw error
            setSession(creds ? { user: creds.user, session: creds.session } : null)
            setPage('chat')
          }} onSignup={async (creds) => { 
            const { error } = await supabase.auth.signUp(creds)
            if (error) throw error
          }} />
        )}

        {page === 'new' && (
          <div className="new-conv">
            <h2>New Conversation</h2>
            <input
              value={newTitle}
              onChange={e => setNewTitle(e.target.value)}
              placeholder="Title (first 60 chars of question)"
              maxLength={60}
              className="input-field"
            />
            <button onClick={handleNewConversation} className="btn-primary">
              Start Chat
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

export default App