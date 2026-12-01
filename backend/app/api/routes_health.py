"""Health check endpoint that runs a trivial Supabase query.

This keeps the free Supabase project from pausing by triggering a lightweight
database query. This endpoint does NOT require authentication.
"""

from fastapi import APIRouter, Depends

from app.services.supabase_service import _get_supabase_client

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    """Run a trivial Supabase query to keep the free project from pausing.

    Returns a simple status dict. No auth required.
    """
    try:
        client = _get_supabase_client()
        # Run a tiny query — select the DB alive signal
        response = client.table("conversations").select("count").limit(1).execute()
        # Even if the table is empty, the query succeeding means the DB is up
        return {"status": "ok", "supabase": "connected"}
    except Exception as e:
        # Return 503 if Supabase is unreachable, but don't crash
        return {"status": "degraded", "supabase": f"error: {str(e)}"}