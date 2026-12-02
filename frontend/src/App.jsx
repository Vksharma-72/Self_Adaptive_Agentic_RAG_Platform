import { useEffect, useState } from 'react'
import { supabase } from './lib/supabase.js'
import { askQuestion, listConversations, getMessages, deleteConversation } from './lib/api.js'
import { Chat } from './components/Chat'
import { Sidebar } from './components/Sidebar'
import { Login } from './components/Login'
import { useAuth } from './lib/auth'

function App() {
  const { user, loading } = useAuth()
  const [session, setSession] = useState(null)
  const [page, setPage] = useState(loading ? 'loading' : !session ? 'login' : 'chat')
  const [conversations, setConversations] = useState([])
  const [activeConversation, setActiveConversation] = useState(null)
  const [newTitle, setNewTitle] = useState('')
  const [input, setInput] = useState('')
  const [loadingRag, setLoadingRag] = useState(false)
  const [error, setError] = useState(null)

  // Initialize the Supabase session and listen for auth changes.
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

  // Refresh conversations whenever the active conversation or session changes.
  useEffect(() => {
    if (!activeConversation) return
    listConversations(session?.access_token ?? undefined).then((convs) =>
      setConversations(convs),
    )
  }, [activeConversation, session])

  if (page === 'loading') return (
    <div className="loading">
      <h2>Loading...</h2>
      <p>Initializing Supabase authentication...</p>
    </div>
  )

  if (page === 'login') return (
    <Login
      onLogin={(userData, sess) => setSession(sess ?? null)}
      onSignup={(userData, sess) => setSession(sess ?? null)}
    />
  )

  const handleSend = async (q) => {
    if (!q.trim() || !activeConversation) return
    setLoadingRag(true)
    setError(null)
    try {
      const result = await askQuestion(q, activeConversation.id, session?.access_token)
      setInput('')
      if (!newTitle) setNewTitle(q.substring(0, 60))
      // Refresh messages so the new assistant message appears
      getMessages(activeConversation.id, session?.access_token).then((msgs) => {})
    } catch (e) {
      setError(e.message)
    }
    setLoadingRag(false)
  }

  const handleNewConversation = async () => {
    const title = newTitle || 'New conversation'
    setNewTitle('')
    setActiveConversation(null)
    setConversations([])
  }

  const handleDelete = async (id) => {
    if (confirm('Delete this conversation?')) {
      try {
        await deleteConversation(id, session?.access_token)
      } catch (e) {
        setError(e.message)
      }
      setConversations(conversations.filter((c) => c.id !== id))
      if (activeConversation?.id === id) setActiveConversation(null)
    }
  }

  const handleSignOut = async () => {
    try {
      await supabase.auth.signOut()
    } finally {
      setSession(null)
      setActiveConversation(null)
      setConversations([])
    }
  }

  return (
    <div className="app">
      <header>
        <h1>Self+Web RAG</h1>
        {user ? (
          <button onClick={handleSignOut}>Sign out</button>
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
              onSelect={setActiveConversation}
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
        )}
      </div>
    </div>
  )
}

export default App
