import { useState, useEffect, useRef } from 'react'
import { getMessages } from '../lib/api.js'
import { MessageBubble } from './MessageBubble'
import { Sources } from './Sources'

export function Chat({ conversationId, onSend, loading, error }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [typing, setTyping] = useState(false)
  const [sending, setSending] = useState(false)
  const [showError, setShowError] = useState(false)
  const inputRef = useRef(null)
  const messagesEndRef = useRef(null)

  // Auto-scroll to bottom whenever messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Load messages when conversation changes
  useEffect(() => {
    if (!conversationId) return
    loadMessages()
  }, [conversationId])

  const loadMessages = async () => {
    try {
      const data = await getMessages(conversationId)
      setMessages(data || [])
    } catch (e) {
      setShowError(true)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault()
      if (e.shiftKey) {
        const val = inputRef.current?.value || ''
        setInput(val + '\n')
      } else {
        if (input.trim()) {
          handleSend(input)
          setInput('')
          inputRef.current?.focus()
        }
      }
    }
  }

  const handleInputChange = (e) => {
    setInput(e.target.value)
  }

  const handleSend = async (q) => {
    if (!q.trim() || !conversationId) return
    setSending(true)
    setTyping(true)
    setShowError(false)
    try {
      await onSend(q)
      setInput('')
      loadMessages()
    } catch (e) {
      setShowError(true)
    } finally {
      setSending(false)
      setTyping(false)
    }
  }

  const handleRetry = async () => {
    setShowError(false)
    if (!input.trim()) return
    setSending(true)
    setTyping(true)
    try {
      await onSend(input)
      setInput('')
      loadMessages()
    } catch (e) {
      setShowError(true)
    } finally {
      setSending(false)
      setTyping(false)
    }
  }

  return (
    <div className="chat-view">
      <div className="message-list" ref={messagesEndRef}>
        {messages.length === 0 && !typing && !sending && !showError ? (
          <div className="chat__empty-state">
            <div className="chat__empty-icon">💬</div>
            <h3>Start the conversation</h3>
            <p>
              Ask anything — the agent will search your documents and the web
              to give you a well-sourced answer.
            </p>
          </div>
        ) : (
          messages.map((msg) => (
            <MessageBubble key={msg.id} message={msg} />
          ))
        )}

        {(typing || sending) && (
          <div className="typing">
            <span className="typing__dot"></span>
            <span className="typing__dot"></span>
            <span className="typing__dot"></span>
          </div>
        )}

        {showError && (
          <p className="chat__error">
            Error sending message.{' '}
            <button
              className="chat__error-btn"
              onClick={handleRetry}
              style={{
                background: 'var(--color-error)',
                color: '#fff',
                borderRadius: '6px',
                padding: '0.25rem 0.75rem',
                fontSize: '0.75rem',
                fontWeight: 500,
                marginLeft: 'auto',
              }}
            >
              Retry
            </button>
          </p>
        )}
      </div>

      <div className="chat__input-area">
        <div className="input__wrapper">
          <textarea
            ref={inputRef}
            className="input__textarea"
            value={input}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            placeholder={sending || typing ? 'Assistant is typing...' : 'Ask a question...'}
            rows={1}
            maxLength={2000}
            disabled={sending || typing || !conversationId}
          />
          <button
            className="input__send"
            onClick={() => {
              if (input.trim()) {
                handleSend(input)
                setInput('')
              }
            }}
            disabled={sending || typing || !input.trim() || !conversationId}
            aria-label="Send message"
          >
            {sending || typing ? '⏳' : '▶'}
          </button>
        </div>
      </div>
    </div>
  )
}
