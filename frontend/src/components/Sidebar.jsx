import { useState } from 'react'
import { deleteConversation } from '../lib/api.js'

export function Sidebar({
  conversations,
  activeId,
  onSelect,
  onDelete,
  onLoadConversations,
}) {
  const [collapsed, setCollapsed] = useState(false)

  const handleToggle = () => {
    setCollapsed((prev) => {
      const next = !prev
      // Load conversations when opening the sidebar
      if (next && onLoadConversations) {
        onLoadConversations()
      }
      return next
    })
  }

  const handleDelete = async (id) => {
    if (window.confirm('Delete this conversation?')) {
      try {
        await deleteConversation(id)
      } catch (e) {
        // Error handled by parent
      }
      onDelete(id)
    }
  }

  return (
    <aside className={`sidebar ${collapsed ? 'collapsed' : ''}`}>
      <div className="sidebar__header">
        <div className="sidebar__title">Conversations</div>
        <button
          className="sidebar__toggle"
          onClick={handleToggle}
          aria-label={collapsed ? 'Show sidebar' : 'Hide sidebar'}
        >
          {collapsed ? 'Show' : 'Hide'}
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
                  conv.id === activeId ? 'sidebar__item--active' : ''
                }`}
                onClick={() => onSelect(conv.id)}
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

      <button
        onClick={() => onSelect(null)}
        className="sidebar__new-btn"
        aria-label="New conversation"
      >
        + New chat
      </button>
    </aside>
  )
}
