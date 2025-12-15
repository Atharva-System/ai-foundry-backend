# app/obo.py
import os
import msal

TENANT_ID = os.getenv("TENANT_ID")
CLIENT_ID = os.getenv("BACKEND_CLIENT_ID")
CLIENT_SECRET = os.getenv("BACKEND_CLIENT_SECRET")

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"

_msal = msal.ConfidentialClientApplication(
    client_id=CLIENT_ID,
    client_credential=CLIENT_SECRET,
    authority=AUTHORITY,
)

def get_obo_token(user_access_token: str, scope: str) -> str:
    result = _msal.acquire_token_on_behalf_of(
        user_assertion=user_access_token,
        scopes=[scope],
    )
    if "access_token" not in result:
        raise RuntimeError(result)
    return result["access_token"]
