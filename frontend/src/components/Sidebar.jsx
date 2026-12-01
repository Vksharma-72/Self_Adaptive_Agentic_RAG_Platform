import { useState } from 'react'
import { listConversations, deleteConversation } from '../lib/api.js'

export function Sidebar({ conversations, activeId, onSelect, onDelete }) {
  const [collapsed, setCollapsed] = useState(false)

  const handleDelete = async (id) => {
    if (confirm('Delete this conversation?')) {
      await deleteConversation(id)
      onDelete(id)
    }
  }

  return (
    <aside className={`sidebar ${collapsed ? 'collapsed' : ''}`}>
      <div className="sidebar-header">
        <h3>Conversations</h3>
        <button onClick={() => setCollapsed(!collapsed)} className="toggle-btn">
          {collapsed ? 'Show' : 'Hide'}
        </button>
      </div>

      {conversations.length === 0 ? (
        <p className="empty-state">No conversations yet</p>
      ) : (
        <ul className="conversation-list">
          {conversations.map((conv) => (
            <li
              key={conv.id}
              className={`conversation-item ${conv.id === activeId ? 'active' : ''}`}
              onClick={() => onSelect(conv.id)}
            >
              <span className="conv-title">{conv.title || 'Untitled'}</span>
              <small className="conv-date">
                {new Date(conv.created_at).toLocaleDateString()}
              </small>
            </li>
          ))}
        </ul>
      )}

      <button onClick={() => onSelect(null)} className="new-conv-btn">
        New chat
      </button>
    </aside>
  )
}