import { useState } from 'react'
import { Markdown } from './Sources.jsx'

export function MessageBubble({ message }) {
  const [showSources, setShowSources] = useState(false)

  return (
    <div className="message-bubble">
      <div className="bubble-content">
        <div className="message-text">{message.content}</div>
        {message.sources && message.sources.length > 0 && (
          <div className="sources-toggle">
            <button onClick={e => setShowSources(!showSources)}>
              {showSources ? 'Hide sources' : 'Show sources'}
            </button>
          </div>
        )}
      </div>

      {showSources && message.sources.length > 0 && (
        <div className="sources-list">
          <Markdown sources={message.sources} />
        </div>
      )}
    </div>
  )
}