"""Workspace-specific dashboard tools shared by both interfaces."""

import json

# Base catalog — industry-neutral items.
# Agent shortcuts are injected dynamically from business_config so that
# a landscaping workspace does not see repair-specific agents.
CATALOG = [
    {"id": "metric_today_visits", "label": "Today's visits", "category": "metric"},
    {"id": "metric_unassigned", "label": "Unassigned work orders", "category": "metric"},
    {"id": "metric_completed", "label": "Completed today", "category": "metric"},
    {"id": "team_follow_ups", "label": "Team follow-ups", "category": "tool"},
    {"id": "technician_calendar", "label": "Technician calendar", "category": "tool"},
    {"id": "property_lookup", "label": "Property lookup", "category": "tool"},
    # agent_intake and agent_regional are kept for backwards-compat with COMP-01
    {"id": "agent_intake", "label": "Repair Intake Agent shortcut", "category": "agent"},
    {"id": "agent_regional", "label": "Regional Equipment Model Agent shortcut", "category": "agent"},
    {"id": "stock_supplier", "label": "Stock & supplier offers", "category": "tool"},
    {"id": "daily_figures", "label": "Daily operating figures", "category": "tool"},
    {"id": "agent_catalog", "label": "Agent catalog", "category": "tool"},
    {"id": "knowledge_base", "label": "Knowledge base", "category": "tool"},
]
CATALOG_MAP = {item["id"]: item for item in CATALOG}


def _get_industry_catalog(conn, workspace_id: str) -> list[dict]:
    """
    Return an augmented catalog with agent entries derived from the workspace's
    approved business_config (industry template).  Falls back to the base CATALOG
    so appliance-repair workspaces (COMP-01) are unaffected.
    """
    try:
        from industry_config import template_from_db_dict
        row = conn.execute(
            "SELECT config_json, industry_id FROM business_config WHERE workspace_id=?",
            (workspace_id,),
        ).fetchone()
        if not row or not row["config_json"]:
            return CATALOG

        d = json.loads(row["config_json"])
        tmpl = template_from_db_dict(d)

        # Build agent entries from template
        agent_items = []
        for a in tmpl.agents:
            if a.relevance == "not_applicable":
                continue
            agent_items.append({
                "id": a.id,
                "label": a.name,
                "category": "agent",
                "scope": a.scope,
                "relevance": a.relevance,
                "reason": a.reason,
            })

        # Non-agent base items (metrics + tools)
        base_non_agents = [item for item in CATALOG if item["category"] != "agent"]
        return base_non_agents + agent_items
    except Exception:
        return CATALOG
