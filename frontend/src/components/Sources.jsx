import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

export const Sources = ({ sources }) => {
  if (!sources || sources.length === 0) return null

  return (
    <div className="sources">
      <span className="sources__label">Sources</span>
      <div className="sources__list">
        {sources.map((source, index) => (
          <div key={index} className="source">
            <div className="source__icon">{index + 1}</div>
            <div className="source__content">
              <span className="source__title">
                {source.title || source.filename || `Source ${index + 1}`}
              </span>
              {source.url ? (
                <a
                  className="source__url"
                  href={source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {source.url.length > 60
                    ? source.url.slice(0, 60) + '…'
                    : source.url}
                </a>
              ) : (
                <span className="source__url">
                  {source.page ? `Page ${source.page}` : 'Document'}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

// Named export for backward compatibility
export const Markdown = Sources
export default Sources
