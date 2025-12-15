import json
from functools import lru_cache
from typing import Any, Dict, List

from .config import AGENTS_CONFIG_PATH

@lru_cache(maxsize=1)
def load_agents_config() -> Dict[str, Any]:
    with open(AGENTS_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def get_visible_agents(user_group_ids: List[str]) -> List[Dict[str, Any]]:
    cfg = load_agents_config()
    agents = cfg.get("agents", []) or []
    rbac_groups = cfg.get("rbac_groups", {}) or {}

    visible = []
    for a in agents:
        if not a.get("enabled", False):
            continue

        required_key = a.get("required_group")
        if required_key is None:
            visible.append(a)
            continue

        required_group_id = rbac_groups.get(required_key)
        if required_group_id and required_group_id in user_group_ids:
            visible.append(a)

    return [
        {"agent_id": a["agent_id"], "display_name": a["display_name"], "required_group": a.get("required_group")}
        for a in visible
    ]
