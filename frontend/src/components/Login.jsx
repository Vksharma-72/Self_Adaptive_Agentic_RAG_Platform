import { useState } from 'react'
import { supabase } from '../lib/supabase.js'

export function Login({ onLogin, onSignup }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [mode, setMode] = useState('signin') // 'signin' or 'signup'
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      if (mode === 'signin') {
        const { data, error: err } = await supabase.auth.signInWithPassword({
          email,
          password,
        })
        if (err) throw err
        onLogin(data.user, data.session)
      } else {
        const { data, error: err } = await supabase.auth.signUp({
          email,
          password,
        })
        if (err) throw err
        onSignup(data.user, data.session)
      }
    } catch (err) {
      setError(err.message || 'Authentication failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="login">
      <div className="login__card">
        <div className="login__header">
          <div className="login__logo">RAG</div>
          <div className="login__title">
            {mode === 'signin' ? 'Welcome back' : 'Create account'}
          </div>
          <div className="login__subtitle">
            {mode === 'signin'
              ? 'Sign in to continue to Self+Web RAG'
              : 'Join us to start your secure RAG journey'}
          </div>
        </div>

        <form className="login__form" onSubmit={handleSubmit}>
          <div className="login__field">
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              type="email"
              className="login__input"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              autoComplete="email"
              autoCapitalize="none"
            />
          </div>
          <div className="login__field">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              className="login__input"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              autoComplete="new-password"
            />
          </div>
          <button
            type="submit"
            className="login__btn"
            disabled={submitting}
          >
            {submitting ? 'Processing…' : mode === 'signin' ? 'Sign in' : 'Create account'}
          </button>
        </form>

        <div className="login__divider">
          <span>Or</span>
        </div>

        <div className="login__switch">
          {mode === 'signin' ? (
            <span>
              Don't have an account?{' '}
              <button
                type="button"
                className="login__switch-link"
                onClick={() => setMode('signup')}
              >
                Create account
              </button>
            </span>
          ) : (
            <span>
              Already have an account?{' '}
              <button
                type="button"
                className="login__switch-link"
                onClick={() => setMode('signin')}
              >
                Sign in
              </button>
            </span>
          )}
        </div>

        {error && (
          <div className="login__error">⚠️ {error}</div>
        )}
      </div>
    </div>
  )
}
