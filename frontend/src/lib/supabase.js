import { createClient } from '@supabase/supabase-js'

// Initialize Supabase client with environment variables
// These should be set in .env as VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
)