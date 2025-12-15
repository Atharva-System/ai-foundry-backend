import os
import httpx
from app.obo import get_obo_token

PROJECT_ENDPOINT = os.getenv("PROJECT_ENDPOINT", "").rstrip("/")
if not PROJECT_ENDPOINT:
    raise RuntimeError("PROJECT_ENDPOINT env var is required")

API_VERSION = "v1"
FOUNDRY_SCOPE = os.getenv("FOUNDRY_SCOPE", "https://ai.azure.com/.default")


def _get_foundry_token_obo(user_access_token: str) -> str:
    return get_obo_token(user_access_token, FOUNDRY_SCOPE)


async def create_thread_and_run(user_access_token: str, agent_id: str, user_message: str) -> dict:
    """
    POST {endpoint}/threads/runs?api-version=v1
    """
    url = f"{PROJECT_ENDPOINT}/threads/runs"
    params = {"api-version": API_VERSION}
    payload = {
        "assistant_id": agent_id,
        "thread": {
            "messages": [
                {"role": "user", "content": user_message}
            ]
        }
    }

    token = _get_foundry_token_obo(user_access_token)

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, params=params, json=payload, headers={"Authorization": f"Bearer {token}"})
        r.raise_for_status()
        return r.json()


async def get_run(user_access_token: str, thread_id: str, run_id: str) -> dict:
    """
    GET {endpoint}/threads/{threadId}/runs/{runId}?api-version=v1
    """
    url = f"{PROJECT_ENDPOINT}/threads/{thread_id}/runs/{run_id}"
    params = {"api-version": API_VERSION}
    token = _get_foundry_token_obo(user_access_token)

    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url, params=params, headers={"Authorization": f"Bearer {token}"})
        r.raise_for_status()
        return r.json()


async def list_messages(user_access_token: str, thread_id: str) -> dict:
    """
    GET {endpoint}/threads/{threadId}/messages?api-version=v1
    """
    url = f"{PROJECT_ENDPOINT}/threads/{thread_id}/messages"
    params = {"api-version": API_VERSION}
    token = _get_foundry_token_obo(user_access_token)

    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url, params=params, headers={"Authorization": f"Bearer {token}"})
        r.raise_for_status()
        return r.json()


def extract_latest_assistant_text(messages_payload: dict) -> str:
    """
    Robust extraction of assistant text from Foundry messages response
    """
    items = messages_payload.get("data") or messages_payload.get("value") or []
    assistant_messages = [m for m in items if m.get("role") == "assistant"]

    if not assistant_messages:
        return ""

    msg = assistant_messages[-1]
    content = msg.get("content", [])

    texts = []
    for part in content:
        if part.get("type") == "text":
            text_obj = part.get("text") or {}
            value = text_obj.get("value")
            if value:
                texts.append(value)

    return "\n".join(texts).strip()
