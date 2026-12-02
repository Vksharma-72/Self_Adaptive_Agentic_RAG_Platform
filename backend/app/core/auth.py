"""FastAPI dependency for getting the current authenticated user from a Supabase JWT.

Verifies the JWT signature, expiry, and audience ("authenticated") using the
method specified in the project config:
  - If SUPABASE_JWKS_URL is set (and valid): verify using JWKS (asymmetric keys).
  - Otherwise / as fallback: verify using the shared JWT secret (SUPABASE_JWT_SECRET).

Returns the user's 'sub' (id) and 'email' claims. Returns 401 for missing or
invalid tokens. Caches the JWKS cache if applicable.
"""

import time
from typing import Dict, Any, Optional
from urllib.parse import urlparse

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


def _is_valid_http_url(url: Optional[str]) -> bool:
    """Return True if ``url`` is a non-empty http(s) URL."""
    if not url:
        return False
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def _resolve_jwks_url() -> Optional[str]:
    """Resolve a valid JWKS URL from settings.

    Prefers the explicitly configured SUPABASE_JWKS_URL, falling back to
    constructing one from SUPABASE_URL. Returns None if no valid URL can be
    built (so the caller can fall back to shared-secret verification).
    """
    settings = _get_settings()

    if _is_valid_http_url(settings.SUPABASE_JWKS_URL):
        return settings.SUPABASE_JWKS_URL.strip()

    if settings.SUPABASE_URL:
        constructed = f"{settings.SUPABASE_URL.strip().rstrip('/')}/.well-known/jwks.json"
        if _is_valid_http_url(constructed):
            return constructed

    return None


def _get_jwks_keys() -> list:
    """Fetch and cache JWKS keys from Supabase.

    Supabase provides a JWKS endpoint at .well-known/jwks.json relative to
    the SUPABASE_URL. Returns a list of RSA public key objects.
    """
    global _jwks_cache, _jwks_fetch_time

    jwks_url = _resolve_jwks_url()
    if jwks_url is None:
        # No valid JWKS URL — caller should fall back to shared-secret verification.
        return []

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

    if not settings.SUPABASE_JWT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Supabase JWT secret not configured",
        )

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
    Falls back to shared-secret verification if JWKS is not configured.
    """
    from jwt import PyJWKClient

    settings = _get_settings()

    jwks_url = _resolve_jwks_url()
    if jwks_url is None:
        # No valid JWKS URL — fall back to shared-secret verification.
        return _verify_jwt_secret(token)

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
    except HTTPException:
        # _verify_jwt_secret raised HTTPException (e.g. misconfigured) — re-raise.
        raise
    except Exception as e:
        # JWKS verification failed — try shared-secret fallback if configured.
        if settings.SUPABASE_JWT_SECRET:
            return _verify_jwt_secret(token)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"JWKS verification failed: {str(e)}",
        )


def get_current_user(request: Request) -> Dict[str, str]:
    """FastAPI dependency that reads the Authorization: Bearer token,
    verifies the signature, expiry and audience, and returns the user id
    (sub claim) and email.

    Returns 401 for missing or invalid tokens.
    Tries JWKS verification first (if a valid JWKS URL is configured), then
    falls back to shared-secret verification (SUPABASE_JWT_SECRET).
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

    # Choose verification method: JWKS if a valid URL is configured,
    # otherwise shared JWT secret. JWKS verification gracefully falls back
    # to the shared secret if it cannot be used.
    if _resolve_jwks_url() is not None or not settings.SUPABASE_JWT_SECRET:
        try:
            payload = _verify_jwt_jwks(token)
        except HTTPException:
            # If JWKS path raised 401 (bad token), re-raise. If it raised
            # 500 (misconfigured), try shared-secret fallback.
            if settings.SUPABASE_JWT_SECRET:
                payload = _verify_jwt_secret(token)
            else:
                raise
    else:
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
