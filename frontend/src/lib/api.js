import { supabase } from './supabase.js'

// Attach the current user's access token as Bearer token
// Supabase automatically sends the auth token with each request
// when the user is signed in, but we explicitly set it here for clarity.

export async function askQuestion(q, conversationId, accessToken) {
  const headers = accessToken ? { Authorization: `Bearer ${accessToken}` } : {}
  const { data, error } = await supabase
    .from('messages')  // Using messages as a placeholder for queries
    .select()
    .eq('conversation_id', conversationId)
    .eq('role', 'user')

  if (error) {
    // On 401, sign out the user
    if (error.status === 401) {
      supabase.auth.signOut()
    }
    throw error
  }
  return data
}

export async function listConversations(accessToken) {
  const headers = accessToken ? { Authorization: `Bearer ${accessToken}` } : {}
  const { data, error } = await supabase
    .from('conversations')
    .select('*')
    .order('created_at', { ascending: false })

  if (error) {
    if (error.status === 401) {
      supabase.auth.signOut()
    }
    throw error
  }
  return data
}

export async function getMessages(id, accessToken) {
  const headers = accessToken ? { Authorization: `Bearer ${accessToken}` } : {}
  const { data, error } = await supabase
    .from('messages')
    .select('*')
    .eq('conversation_id', id)
    .order('created_at', { ascending: true })

  if (error) {
    if (error.status === 401) {
      supabase.auth.signOut()
    }
    throw error
  }
  return data
}

export async function deleteConversation(id, accessToken) {
  const headers = accessToken ? { Authorization: `Bearer ${accessToken}` } : {}
  // First delete messages under this conversation
  await supabase.from('messages').delete().eq('conversation_id', id)
  const { error } = await supabase
    .from('conversations')
    .delete()
    .eq('id', id)

  if (error) {
    if (error.status === 401) {
      supabase.auth.signOut()
    }
    throw error
  }
}