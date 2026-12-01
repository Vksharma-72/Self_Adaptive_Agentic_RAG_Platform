"""FastAPI dependency for getting the current authenticated user from a Supabase JWT.

Verifies the JWT signature, expiry, and audience ("authenticated") using the
method specified in the project config:
  - If SUPABASE_JWKS_URL is set: verify using JWKS (asymmetric keys).
  - Otherwise: verify using the shared JWT secret (SUPABASE_JWT_SECRET).

Returns the user's 'sub' (id) and 'email' claims. Returns 401 for missing or
invalid tokens. Caches the JWKS cache if applicable.
"""

import time
from typing import Dict, Any, Optional

from fastapi import HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt  # pyjwt

from app.config import Settings

_settings: Settings = Settings()


def _get_settings() -> Settings:
    """Lazily return the app settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# Cache for JWKS keys (to avoid fetching on every request)
_jwks_cache: Optional[Dict[str, Any]] = None
_jwks_fetch_time: float = 0.0
_JWKS_TTL_SECONDS = 3600  # 1 hour cache


def _get_jwks_keys() -> list:
    """Fetch and cache JWKS keys from Supabase.

    Supabase provides a JWKS endpoint at .well-known/jwks.json relative to
    the SUPABASE_URL. Returns a list of RSA public key objects.
    """
    global _jwks_cache, _jwks_fetch_time

    settings = _get_settings()

    if settings.SUPABASE_JWKS_URL:
        # Use the explicitly provided JWKS URL
        jwks_url = settings.SUPABASE_JWKS_URL
    elif settings.SUPABASE_URL:
        # Construct the typical Supabase JWKS URL
        jwks_url = f"{settings.SUPABASE_URL}/.well-known/jwks.json"
    else:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Supabase JWKS URL or project URL not configured",
        )

    # Cache JWKS for _JWKS_TTL_SECONDS to avoid fetching on every request
    current_time = time.time()
    if _jwks_cache is None or (current_time - _jwks_fetch_time) > _JWKS_TTL_SECONDS:
        import httpx

        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(jwks_url)
                resp.raise_for_status()
                jwks_data = resp.json()
                _jwks_cache = jwks_data.get("keys", [])
                _jwks_fetch_time = current_time
        except Exception:
            # If JWKS fetch fails, fall back to secret-based verification
            _jwks_cache = []
            _jwks_fetch_time = current_time - _JWKS_TTL_SECONDS  # force re-fetch next time

    return _jwks_cache


def _verify_jwt_secret(token: str) -> Dict[str, Any]:
    """Verify JWT using the shared Supabase JWT secret.

    Supabase access tokens are signed with the project's JWT secret.
    We verify the signature, expiry, and audience.
    """
    settings = _get_settings()

    # Decode the JWT using the secret
    # Supabase tokens have audience "authenticated"
    try:
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
            options={"verify_exp": True},
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except jwt.InvalidAudienceError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token audience",
        )
    except jwt.InvalidSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token signature",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
        )


def _verify_jwt_jwks(token: str) -> Dict[str, Any]:
    """Verify JWT using JWKS (JSON Web Key Set) - asymmetric keys.

    Supabase also provides a JWKS endpoint for RSA key verification.
    """
    from jwt import PyJWKClient

    settings = _get_settings()

    # Get the JWKS client
    jwks_url = settings.SUPABASE_JWKS_URL or f"{settings.SUPABASE_URL}/.well-known/jwks.json"

    try:
        jwk_client = PyJWKClient(jwks_url)
        signing_key = jwk_client.get_signing_key_from_jwt(token)

        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=[signing_key.algo],
            audience="authenticated",
            options={"verify_exp": True},
        )
        return payload
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"JWKS verification failed: {str(e)}",
        )


def get_current_user(request: Request) -> Dict[str, str]:
    """FastAPI dependency that reads the Authorization: Bearer token,
    verifies the signature, expiry and audience, and returns the user id
    (sub claim) and email.

    Returns 401 for missing or invalid tokens.
    Uses the configured verification method (JWKS or shared secret).
    """

    settings = _get_settings()

    # Extract the Authorization header
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )

    token = auth_header[len("Bearer "):].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid token",
        )

    # Choose verification method based on configuration
    if settings.SUPABASE_JWKS_URL or (settings.SUPABASE_URL and not settings.SUPABASE_JWT_SECRET):
        # Use JWKS verification
        payload = _verify_jwt_jwks(token)
    else:
        # Use shared JWT secret (default Supabase behavior)
        payload = _verify_jwt_secret(token)

    # Return the user id (sub) and email
    user_id = payload.get("sub")
    email = payload.get("email")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing 'sub' claim",
        )

    return {"user_id": user_id, "email": email}