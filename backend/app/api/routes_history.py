"""History API for Supabase chat conversations.

Endpoints:
  POST /conversations        — create a new conversation for the current user
  GET /conversations         — list all conversations for the current user
  GET /conversations/{id}/messages  — get messages for a conversation
                         (404 if it does not belong to the user)
  DELETE /conversations/{id}       — delete a conversation
"""

from fastapi import APIRouter, Depends, Request, HTTPException, status
from typing import List

from app.core.auth import get_current_user
from app.services.supabase_service import list_conversations, get_messages, create_conversation

from app.config import Settings

router = APIRouter(tags=["history"])


@router.get("/conversations", response_model=List[dict])
def list_my_conversations(request: Request) -> List[dict]:
    """List all conversations for the currently authenticated user."""
    user_info = get_current_user(request)
    user_id = user_info["user_id"]

    conversations = list_conversations(user_id)
    return conversations


@router.post("/conversations", response_model=dict, status_code=201)
def create_my_conversation(
    request: Request,
    title: str = "New conversation",
) -> dict:
    """Create a new conversation for the currently authenticated user."""
    user_info = get_current_user(request)
    user_id = user_info["user_id"]

    conversation = create_conversation(title, user_id)
    return conversation


@router.get("/conversations/{conversation_id}/messages", response_model=List[dict])
def get_conversation_messages(
    conversation_id: str,
    request: Request,
) -> List[dict]:
    """Get messages for a given conversation.

    Returns 404 if the conversation does not belong to the current user.
    """
    user_info = get_current_user(request)
    user_id = user_info["user_id"]

    messages = get_messages(conversation_id, user_id)
    return messages


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    request: Request,
) -> dict:
    """Delete a conversation and all its messages.

    Only the owner of the conversation can delete it.
    """
    from app.services.supabase_service import _get_supabase_client

    user_info = get_current_user(request)
    user_id = user_info["user_id"]

    client = _get_supabase_client()

    # Verify ownership before deleting
    conv_response = client.table("conversations")\
        .select("id")\
        .eq("id", conversation_id)\
        .eq("user_id", user_id)\
        .execute()

    if not conv_response.data:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found or not accessible",
        )

    # Delete the conversation (cascade will delete messages via on_delete)
    client.table("conversations").delete().eq("id", conversation_id).execute()

    return {"detail": "Conversation deleted successfully"}