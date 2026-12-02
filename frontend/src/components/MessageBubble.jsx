import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

export function MessageBubble({ message }) {
  const [showSources, setShowSources] = useState(false)

  return (
    <div className={`message ${
      message.role === 'assistant' ? 'message--assistant' : 'message--user'
    }`}>
    <div className="message__meta">
      {message.role === 'user' ? 'You' : 'Assistant'}
    </div>
    <div className="message__bubble">
      <div className="message__content">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
      </div>
      {message.sources && message.sources.length > 0 && (
        <div className="sources-toggle">
          <button
            onClick={() => setShowSources(!showSources)}
            className="sources-toggle-btn"
          >
            {showSources ? 'Hide sources' : 'Show sources'} ↓
          </button>
        </div>
      )}
    </div>

    {showSources && message.sources.length > 0 && (
      <div className="sources-list">
        <Sources sources={message.sources} />
      </div>
    )}
  </div>
  )
}
