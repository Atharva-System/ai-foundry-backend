# app/foundry.py
import os
import httpx
from app.obo import get_obo_token

PROJECT_ENDPOINT = os.getenv("PROJECT_ENDPOINT", "").rstrip("/")
if not PROJECT_ENDPOINT:
    raise RuntimeError("PROJECT_ENDPOINT env var is required")

FOUNDARY_SCOPE = os.getenv("FOUNDRY_SCOPE", "https://ai.azure.com/.default")

async def list_foundry_agents(user_access_token: str):
    obo_token = get_obo_token(user_access_token, FOUNDARY_SCOPE)

    url = f"{PROJECT_ENDPOINT}/assistants"
    params = {"api-version": "v1"}

    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url, params=params, headers={"Authorization": f"Bearer {obo_token}"})
        r.raise_for_status()
        return r.json()
