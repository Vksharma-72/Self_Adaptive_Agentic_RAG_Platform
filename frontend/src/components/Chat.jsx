import { useState, useEffect, useRef } from 'react'
import { supabase } from '../lib/supabase.js'
import { askQuestion, listConversations, getMessages, deleteConversation } from '../lib/api.js'
import { Markdown } from './Sources.jsx'

export function Chat({ conversationId, onSend, onInputChange, loading, error }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [typing, setTyping] = useState(false)
  const [showError, setShowError] = useState(false)
  const [retry, setRetry] = useState(false)
  const inputRef = useRef(null)
  const messagesRef = useRef(null)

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

  // Send message on Enter (Shift+Enter for newline)
  const handleKeyDown = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault()
      if (e.shiftKey) {
        // Insert newline
        const val = inputRef.current.value
        setInput(val + '\n')
      } else {
        if (input.trim()) {
          onSend(input, conversationId)
          setInput('')
          loadMessages()
        }
      }
    }
  }

  const handleInputChange = (e) => {
    setInput(e.target.value)
  }

  const handleSendClick = async () => {
    if (!input.trim()) return
    setTyping(true)
    try {
      await onSend(input, conversationId)
      setInput('')
      loadMessages()
    } catch (e) {
      setShowError(true)
      setRetry(true)
    }
    setTyping(false)
  }

  const handleRetry = async () => {
    setRetry(false)
    try {
      await onSend(input, conversationId)
      setInput('')
      loadMessages()
    } catch (e) {
      setShowError(true)
      setRetry(true)
    }
  }

  return (
    <div className="chat-view">
      <div className="message-list" ref={messagesRef}>
        {messages.map((msg) => (
          <div key={msg.id} className={`message-bubble ${msg.role === 'assistant' ? 'assistant' : 'user'}`}>
            <div className="bubble-content">
              <div className="message-text">{msg.content}</div>
              {msg.sources && msg.sources.length > 0 && (
                <Sources sources={msg.sources} />
              )}
            </div>
          </div>
        ))}

        {loading && <div className="typing-indicator">
          <span />
          <span />
          <span />
        </div>}

        {showError && (
          <p className="error-message">Error. <button onClick={handleRetry}>Retry</button></p>
        )}

        {retry && showError && (
          <p className="error-message">Error. <button onClick={handleRetry}>Retry</button></p>
        )}
      </div>

      <div className="input-wrapper">
        <textarea
          ref={inputRef}
          value={input}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          placeholder="Type your message..."
          rows={1}
          maxLength={1000}
          className="message-input"
          disabled={loading}
        />
        <button onClick={handleSendClick} className="send-btn" disabled={loading || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  )
}