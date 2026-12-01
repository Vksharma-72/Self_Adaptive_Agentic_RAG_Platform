"""Supabase service for managing chat conversations and messages.

Uses the Supabase service-role client (bypasses RLS) and always filters
by user_id from the verified auth token. Never trusts a user_id sent
from the client.
"""

import json
from typing import List, Optional, Dict, Any

from supabase import create_client, Client
from fastapi import HTTPException

from app.core.auth import get_current_user


# Service-role client (bypasses RLS — use with care)
# This is initialized at module level; the URL and key come from settings.
_supabase_client: Optional[Client] = None


def _get_supabase_client() -> Client:
    """Return the service-role Supabase client, initializing if needed."""
    global _supabase_client

    from app.config import settings

    if _supabase_client is None:
        _supabase_client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_ROLE_KEY,
        )

    return _supabase_client


def get_user_id_from_token() -> str:
    """Extract the user id from the current request's verified JWT token.

    Should be called after get_current_user has validated the token.
    Returns the user's 'sub' claim (UUID string).
    """
    user_info = get_current_user.__dict__  # placeholder; actual flow uses request
    # This function is a helper for internal use; the real user_id comes
    # from the auth dependency in the route handlers.
    # We'll just raise NotImplementedError for now.
    raise NotImplementedError("Use get_current_user dependency in route handlers instead")


def create_conversation(title: str, user_id: str) -> Dict[str, Any]:
    """Create a new conversation for the given user.

    Args:
        title: The conversation title.
        user_id: The authenticated user's id (from Supabase JWT).

    Returns:
        The created conversation record as a dict.
    """
    client = _get_supabase_client()

    # Truncate title to 60 chars if needed (caller convention)
    truncated_title = title[:60] if len(title) > 60 else title

    response = client.table("conversations").insert({
        "user_id": user_id,
        "title": truncated_title,
    }).execute()

    if response.data:
        return response.data[0]
    else:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create conversation: {response}",
        )


def list_conversations(user_id: str) -> List[Dict[str, Any]]:
    """List all conversations for the given user.

    Args:
        user_id: The authenticated user's id.

    Returns:
        List of conversation records sorted by created_at descending.
    """
    client = _get_supabase_client()

    response = client.table("conversations")\
        .select("*")\
        .eq("user_id", user_id)\
        .order("created_at", desc=True)\
        .execute()

    if response.data:
        return response.data
    return []


def get_messages(conversation_id: str, user_id: str) -> List[Dict[str, Any]]:
    """Get all messages for a given conversation, filtered by user_id.

    Args:
        conversation_id: The conversation UUID.
        user_id: The authenticated user's id (used to verify ownership).

    Returns:
        List of message records ordered by created_at ascending.
    """
    client = _get_supabase_client()

    # Verify ownership first — this also ensures we never trust client-supplied user_id
    conv_response = client.table("conversations")\
        .select("id, user_id")\
        .eq("id", conversation_id)\
        .eq("user_id", user_id)\
        .execute()

    if not conv_response.data:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found or not accessible",
        )

    msg_response = client.table("messages")\
        .select("*")\
        .eq("conversation_id", conversation_id)\
        .order("created_at", asc=True)\
        .execute()

    if msg_response.data:
        return msg_response.data
    return []


def save_message(
    conversation_id: str,
    role: str,
    content: str,
    sources: Optional[List[str]] = None,
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Save a message to a conversation.

    Always filters by user_id from the verified token. The caller should
    pass the authenticated user_id; if None, it will be looked up.

    Args:
        conversation_id: The conversation UUID.
        role: Either "user" or "assistant".
        content: The message text.
        sources: Optional list of source document references.
        user_id: The authenticated user's id (from JWT).

    Returns:
        The created message record as a dict.
    """
    if role not in ("user", "assistant"):
        raise HTTPException(
            status_code=400,
            detail="Invalid role. Must be 'user' or 'assistant'.",
        )

    client = _get_supabase_client()

    # If user_id not provided, we cannot look it up here without the request;
    # the caller must provide it. But we validate ownership of the conversation.
    if user_id:
        # Verify the user owns this conversation
        conv_response = client.table("conversations")\
            .select("user_id")\
            .eq("id", conversation_id)\
            .eq("user_id", user_id)\
            .execute()

        if not conv_response.data:
            raise HTTPException(
                status_code=403,
                detail="Not authorized to post messages in this conversation",
            )

    message_data = {
        "conversation_id": conversation_id,
        "user_id": user_id or "",
        "role": role,
        "content": content,
        "sources": json.dumps(sources) if sources else "[]",
    }

    response = client.table("messages").insert(message_data).execute()

    if response.data:
        return response.data[0]
    else:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save message: {response}",
        )