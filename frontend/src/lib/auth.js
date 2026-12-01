import { supabase } from './supabase.js'
import { useEffect, useState } from 'react'

export function useAuth() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Get initial session
    supabase.auth.getSession().then(({ data }) => {
      setUser(data.session?.user ?? null)
      setLoading(false)
    })

    // Listen for session changes (onAuthStateChange in Supabase v2+)
    // Returns { data: { subscription }, error }
    const subscription = supabase.auth.onAuthStateChange((newSession) => {
      setUser(newSession?.user ?? null)
      setLoading(false)
    })

    // Cleanup on unmount
    return () => {
      if (subscription.unsubscribe) {
        subscription.unsubscribe()
      }
    }
  }, [])

  return { user, loading }
}