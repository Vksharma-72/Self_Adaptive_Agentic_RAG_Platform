import { useState } from 'react'

export function WebSearchToggle({ enabled, onChange }) {
  const [isOn, setIsOn] = useState(enabled ?? true)

  const handleToggle = () => {
    const next = !isOn
    setIsOn(next)
    if (onChange) onChange(next)
  }

  const hintText = isOn
    ? 'Assistant may use web search when your documents do not have the answer.'
    : 'Assistant will only answer from your uploaded documents and general knowledge.'

  return (
    <div className="web-search-toggle">
      <label className="web-search-toggle__label">
        <span className="web-search-toggle__text">
          {isOn ? '🌐 Web Search' : '🔒 Web Search Off'}
        </span>
        <button
          className={`web-search-toggle__btn ${isOn ? 'web-search-toggle__btn--on' : ''}`}
          onClick={handleToggle}
          aria-pressed={isOn}
          aria-label={isOn ? 'Disable web search' : 'Enable web search'}
        >
          {isOn ? 'ON' : 'OFF'}
        </button>
      </label>
      <p className="web-search-toggle__hint">{hintText}</p>
    </div>
  )
}
