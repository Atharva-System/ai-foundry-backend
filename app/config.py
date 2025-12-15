import os
from dotenv import load_dotenv

load_dotenv()

TENANT_ID = os.getenv("TENANT_ID", "")
API_AUDIENCE = os.getenv("API_AUDIENCE", "")
AGENTS_CONFIG_PATH = os.getenv("AGENTS_CONFIG_PATH", "./agents-config.json")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

if not TENANT_ID or not API_AUDIENCE:
    raise RuntimeError("TENANT_ID and API_AUDIENCE must be set in environment/.env")
