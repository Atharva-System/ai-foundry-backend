import asyncio
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.foundry import list_foundry_agents
from app.foundry_chat import extract_latest_assistant_text, create_thread_and_run, get_run, list_messages

from .auth import extract_bearer_token, user_from_claims, verify_token
from .config import CORS_ORIGINS
from .rbac import get_visible_agents

app = FastAPI(title="AI Foundry Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS or ["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    agent_id: str
    message: str


async def current_user(request: Request):
    token = extract_bearer_token(request)
    claims = await verify_token(token)
    user = user_from_claims(claims)
    user["access_token"] = token   # ✅ needed for OBO
    return user


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/me")
async def me(user=Depends(current_user)):
    return {"user_id": user["user_id"], "email": user["email"], "groups": user["groups"]}

@app.get("/agents")
async def agents(user=Depends(current_user)):
    foundry_resp = await list_foundry_agents(user["access_token"])
    data = foundry_resp.get("data", foundry_resp.get("value", []))
    return {
        "agents": [{"agent_id": a.get("id"), "display_name": a.get("name") or a.get("id")} for a in data]
    }

def pick(d, *paths):
    for p in paths:
        cur = d
        ok = True
        for key in p:
            if not isinstance(cur, dict) or key not in cur:
                ok = False
                break
            cur = cur[key]
        if ok and cur:
            return cur
    return None

@app.post("/chat")
async def chat(req: ChatRequest, user=Depends(current_user)):
    """
    Chat with a Foundry agent using USER-DELEGATED token (OBO) so MCP tools can
    receive user identity (OAuth passthrough).
    """

    if not req.agent_id or not req.message.strip():
        raise HTTPException(status_code=400, detail="agent_id and message are required")

    user_access_token = user.get("access_token")
    if not user_access_token:
        raise HTTPException(status_code=401, detail="Missing user access token for OBO")

    # 1) Create thread + run (USER token via OBO inside foundry_chat)
    resp = await create_thread_and_run(user_access_token, req.agent_id, req.message)

    # Extract thread/run ids from possible response shapes
    thread_id = pick(
        resp,
        ("thread_id",),
        ("thread", "id"),
        ("data", "thread_id"),
        ("data", "thread", "id"),
    )

    run_id = pick(
        resp,
        ("run_id",),
        ("id",),  # often resp.id is run id
        ("run", "id"),
        ("data", "run_id"),
        ("data", "id"),
        ("data", "run", "id"),
    )

    if not thread_id or not run_id:
        return {"error": "Unexpected Foundry response", "raw": resp}

    # 2) Poll run until completed
    final_status = None
    for _ in range(45):  # up to ~45s
        run = await get_run(user_access_token, thread_id, run_id)
        status = run.get("status")
        final_status = status
        if status in ("completed", "failed", "cancelled", "expired"):
            break
        await asyncio.sleep(1)

    if final_status != "completed":
        # If tool execution failed, this helps debugging MCP issues
        return {
            "thread_id": thread_id,
            "run_id": run_id,
            "status": final_status,
            "error": "Run did not complete successfully",
        }

    # 3) Read messages and return assistant reply
    msgs = await list_messages(user_access_token, thread_id)
    answer = extract_latest_assistant_text(msgs) or "(assistant returned no text)"

    return {"thread_id": thread_id, "run_id": run_id, "answer": answer}



