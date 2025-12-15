from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException, Request
from jose import jwt
from jose.exceptions import JWTError

from .config import TENANT_ID, API_AUDIENCE


AUTHORITY = f"https://sts.windows.net/{TENANT_ID}/"
JWKS_URL = f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys"

_jwks_cache: Optional[Dict[str, Any]] = None

async def _get_jwks() -> Dict[str, Any]:
    global _jwks_cache
    if _jwks_cache:
        return _jwks_cache
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(JWKS_URL)
        r.raise_for_status()
        _jwks_cache = r.json()
        return _jwks_cache

def extract_bearer_token(request: Request) -> str:
    auth = request.headers.get("authorization") or request.headers.get("Authorization")
    if not auth or not auth.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    return auth.split(" ", 1)[1].strip()

async def verify_token(token: str) -> Dict[str, Any]:
    jwks = await _get_jwks()

    try:
        header = jwt.get_unverified_header(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token header")

    kid = header.get("kid")
    if not kid:
        raise HTTPException(status_code=401, detail="Missing kid")

    key = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
    if not key:
        raise HTTPException(status_code=401, detail="Signing key not found")

    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=API_AUDIENCE,
            issuer=AUTHORITY,
            options={"verify_signature": True, "verify_aud": True, "verify_iss": True, "verify_exp": True},
        )
        return claims
    except JWTError as e:
        raise HTTPException(status_code=401, detail=f"Token validation failed: {str(e)}")

def user_from_claims(claims: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "user_id": claims.get("oid") or claims.get("sub"),
        "email": claims.get("preferred_username") or claims.get("upn") or claims.get("email"),
        "groups": claims.get("groups") or [],
        "raw_claims": claims,
    }
