import React from 'react'
import ReactMarkdown from 'react-markdown'

// Sources component - renders source references as markdown
export const Sources = ({ sources }) => {
  if (!sources || sources.length === 0) return null
  
  // Transform source objects into markdown-like strings
  const markdownItems = sources.map((source, index) => 
    `[${source.title || 'Source'}](/${source.url || '#'})`
  )
  
  return <ReactMarkdown>{markdownItems.join('  \n')}</ReactMarkdown>
}

// Also export Markdown as named export for import compatibility
export const Markdown = Sources

export default Sources
