import { supabase } from './supabase.js'

// Base URL of the FastAPI backend (set via VITE_API_URL, defaults to local).
const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(
  /\/+$/,
  ''
)

// Build request headers, attaching the user's Supabase access token as a
// Bearer token so the backend can verify the JWT and enforce ownership.
async function authHeaders(accessToken) {
  const headers = { 'Content-Type': 'application/json' }
  if (accessToken) {
    headers['Authorization'] = `Bearer ${accessToken}`
  }
  return headers
}

async function handleResponse(res) {
  if (res.status === 401) {
    supabase.auth.signOut()
  }
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(text || `Request failed with status ${res.status}`)
  }
  if (res.status === 204) return null
  return res.json()
}

/**
 * Ask the RAG agent a question.
 * POST /query  { q, conversation_id? }
 */
export async function askQuestion(q, conversationId, accessToken) {
  const res = await fetch(`${API_URL}/query`, {
    method: 'POST',
    headers: await authHeaders(accessToken),
    body: JSON.stringify({ q, conversation_id: conversationId }),
  })
  return handleResponse(res)
}

/** List the current user's conversations. GET /conversations */
export async function listConversations(accessToken) {
  const res = await fetch(`${API_URL}/conversations`, {
    headers: await authHeaders(accessToken),
  })
  return handleResponse(res)
}

/** Get messages for a conversation. GET /conversations/{id}/messages */
export async function getMessages(id, accessToken) {
  // Guard against missing or "undefined" conversation IDs.
  if (!id || id === "undefined" || String(id).trim() === "") {
    return []
  }
  const res = await fetch(`${API_URL}/conversations/${encodeURIComponent(String(id))}/messages`, {
    headers: await authHeaders(accessToken),
  })
  return handleResponse(res)
}

/** Delete a conversation. DELETE /conversations/{id} */
export async function deleteConversation(id, accessToken) {
  const res = await fetch(`${API_URL}/conversations/${encodeURIComponent(id)}`, {
    method: 'DELETE',
    headers: await authHeaders(accessToken),
  })
  return handleResponse(res)
}
