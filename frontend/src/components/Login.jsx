import { useState } from 'react'
import { supabase } from '../lib/supabase.js'

export function Login({ onLogin, onSignup }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [mode, setMode] = useState('signin') // 'signin' or 'signup'

  // Additional signup fields
  const [userName, setUserName] = useState('')
  const [userAge, setUserAge] = useState('')
  const [userProfession, setUserProfession] = useState('')
  const [purpose, setPurpose] = useState('')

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
        // Validate required signup fields
        if (!userName.trim()) {
          throw new Error('Please enter your name')
        }
        if (!userAge.trim()) {
          throw new Error('Please enter your age')
        }
        if (!userProfession.trim()) {
          throw new Error('Please enter your profession')
        }
        if (!purpose.trim()) {
          throw new Error('Please tell us your purpose for using the app')
        }

        const { data, error: err } = await supabase.auth.signUp({
          email,
          password,
        })
        if (err) throw err

        const user = data.user
        if (user) {
          // Save extended profile details to the profiles table
          const { error: profileErr } = await supabase
            .from('profiles')
            .insert({
              user_id: user.id,
              user_name: userName.trim(),
              user_age: parseInt(userAge, 10) || null,
              user_profession: userProfession.trim(),
              purpose: purpose.trim(),
            })
          if (profileErr) throw profileErr
        }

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
          {mode === 'signup' && (
            <>
              <div className="login__field">
                <label htmlFor="user_name">Full name</label>
                <input
                  id="user_name"
                  type="text"
                  className="login__input"
                  placeholder="e.g. John Doe"
                  value={userName}
                  onChange={(e) => setUserName(e.target.value)}
                  required
                  autoComplete="name"
                />
              </div>

              <div className="login__field">
                <label htmlFor="user_age">Age</label>
                <input
                  id="user_age"
                  type="number"
                  className="login__input"
                  placeholder="e.g. 25"
                  value={userAge}
                  onChange={(e) => setUserAge(e.target.value)}
                  required
                  autoComplete="off"
                />
              </div>

              <div className="login__field">
                <label htmlFor="user_profession">Profession</label>
                <input
                  id="user_profession"
                  type="text"
                  className="login__input"
                  placeholder="e.g. Software Engineer"
                  value={userProfession}
                  onChange={(e) => setUserProfession(e.target.value)}
                  required
                  autoComplete="organization"
                />
              </div>

              <div className="login__field">
                <label htmlFor="purpose">Purpose of using this app</label>
                <textarea
                  id="purpose"
                  className="login__input"
                  placeholder="e.g. Research, studying, work, personal curiosity"
                  value={purpose}
                  onChange={(e) => setPurpose(e.target.value)}
                  required
                  rows={3}
                ></textarea>
              </div>

              <div className="login__divider">
                <span>Or</span>
              </div>
            </>
          )}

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
