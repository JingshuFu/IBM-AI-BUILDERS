"""Dashboard module with metrics and customization."""

import json
import streamlit as st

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


def render_customize(conn, workspace_id):
    st.header("Customize dashboard")

    layout_row = conn.execute(
        "SELECT item_ids FROM dashboard_layout WHERE workspace_id=?",
        (workspace_id,)
    ).fetchone()
    current_ids = json.loads(layout_row["item_ids"]) if layout_row else []

    # Use industry-aware catalog so non-applicable agents are hidden
    industry_catalog = _get_industry_catalog(conn, workspace_id)
    industry_catalog_map = {item["id"]: item for item in industry_catalog}

    st.write("Select and order items to show on your home screen. Pinning adds an item to the home view.")

    with st.form("dashboard_customize"):
        # Show each catalog item with checkbox
        new_selection = []
        for item in industry_catalog:
            checked = item["id"] in current_ids
            if st.checkbox(f"**{item['label']}** ({item['category']})", value=checked, key=f"pin_{item['id']}"):
                new_selection.append(item["id"])

        # Reorder: simple text input of comma-separated IDs
        st.write("**Display order** (paste IDs separated by commas, top first):")
        default_order = ", ".join(new_selection)
        order_input = st.text_input("Order", value=default_order, key="dash_order_input")
        saved = st.form_submit_button("💾 Save layout")

    if saved:
        ordered = [x.strip() for x in order_input.split(",") if x.strip() in new_selection]
        for item_id in new_selection:
            if item_id not in ordered:
                ordered.append(item_id)
        conn.execute(
            """INSERT OR REPLACE INTO dashboard_layout(workspace_id,item_ids,updated_at)
            VALUES(?,?,datetime('now'))""",
            (workspace_id, json.dumps(ordered))
        )
        conn.commit()
        st.success("Layout saved.")
        st.rerun()


def render_dashboard(conn, workspace_id, navigate_fn=None):
    ws = conn.execute("SELECT * FROM workspaces WHERE id=?", (workspace_id,)).fetchone()
    if ws:
        demo_date = ws["demo_date"] or "2026-12-10"
        st.title(ws["name"])
        st.caption(f"Dec 10 · Owner view" if demo_date == "2026-12-10" else f"Date: {demo_date}")
    else:
        demo_date = "2026-12-10"

    layout_row = conn.execute(
        "SELECT item_ids FROM dashboard_layout WHERE workspace_id=?",
        (workspace_id,)
    ).fetchone()
    item_ids = json.loads(layout_row["item_ids"]) if layout_row else []
    # Build industry-aware catalog map for this workspace
    industry_catalog = _get_industry_catalog(conn, workspace_id)
    industry_catalog_map = {item["id"]: item for item in industry_catalog}

    if not item_ids:
        st.info("Your dashboard is empty. Use **Customize dashboard** to add items.")
        return

    # Metrics row
    metric_ids = [i for i in item_ids if i.startswith("metric_")]
    if metric_ids:
        cols = st.columns(len(metric_ids))
        for col, mid in zip(cols, metric_ids):
            with col:
                _render_metric(conn, workspace_id, mid, demo_date)

    # Other items
    for item_id in item_ids:
        if item_id.startswith("metric_"):
            continue
        item = industry_catalog_map.get(item_id) or CATALOG_MAP.get(item_id)
        if not item:
            continue

        st.divider()
        if item_id == "team_follow_ups":
            _render_follow_ups_preview(conn, workspace_id, navigate_fn)
        elif item_id == "technician_calendar":
            _render_calendar_preview(conn, workspace_id, demo_date)
        elif item_id == "property_lookup":
            _render_property_lookup(conn, workspace_id)
        elif item_id == "agent_intake":
            # Appliance-repair specific — only shown for COMP-01 or approved appliance_repair config
            _render_agent_shortcut(conn, workspace_id, "Repair Intake Agent",
                                   "Review incoming requests and prepare work orders.",
                                   navigate_fn, "Repair Intake Agent")
        elif item_id == "agent_regional":
            # Appliance-repair specific
            _render_agent_shortcut(conn, workspace_id, "Regional Equipment Model Agent",
                                   "Look up equipment models by area and type.",
                                   navigate_fn, "Regional Equipment Model Agent")
        elif item["category"] == "agent":
            # Industry-aware agent shortcut from business_config
            _render_agent_shortcut(
                conn, workspace_id, item["label"],
                item.get("reason", ""),
                navigate_fn, "Agent catalog",
            )
        elif item_id == "stock_supplier":
            st.subheader("Stock & supplier offers")
            st.caption("Open **Stock & supplier offers** to check inventory and compare prices.")
            if navigate_fn and st.button("Open Stock & supplier offers"):
                navigate_fn("Stock & supplier offers")
                st.rerun()
        elif item_id == "daily_figures":
            st.subheader("Daily operating figures")
            st.caption("Open **Daily operating figures** to view payments and trips.")
            if navigate_fn and st.button("Open Daily figures"):
                navigate_fn("Daily operating figures")
                st.rerun()
        elif item_id == "agent_catalog":
            st.subheader("Agent catalog")
            st.caption("Open the **Agent catalog** to manage in-house and third-party agents.")
            if navigate_fn and st.button("Open Agent catalog"):
                navigate_fn("Agent catalog")
                st.rerun()
        elif item_id == "knowledge_base":
            st.subheader("Knowledge base")
            st.caption("Open the **Knowledge base** to view approved reminders.")
            if navigate_fn and st.button("Open Knowledge base"):
                navigate_fn("Knowledge base")
                st.rerun()

    # Always show incoming requests if any
    _render_incoming(conn, workspace_id, navigate_fn)


def _render_metric(conn, workspace_id, metric_id, demo_date):
    if metric_id == "metric_today_visits":
        count = conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders WHERE workspace_id=? AND service_date=? "
            "AND status IN ('scheduled','completed','unassigned')",
            (workspace_id, demo_date)
        ).fetchone()[0]
        # Fix #4: single st.metric only — no duplicate, no raw Markdown in st.button
        st.metric("Today's visits", count)

    elif metric_id == "metric_unassigned":
        count = conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders WHERE workspace_id=? AND status='unassigned'",
            (workspace_id,)
        ).fetchone()[0]
        st.metric("Unassigned work orders", count)

    elif metric_id == "metric_completed":
        count = conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders WHERE workspace_id=? "
            "AND date(completed_at)=? AND status='completed'",
            (workspace_id, demo_date)
        ).fetchone()[0]
        st.metric("Completed today", count)


def _render_follow_ups_preview(conn, workspace_id, navigate_fn=None):
    st.subheader("Team follow-ups")
    fus = conn.execute(
        """SELECT fu.*, t.name as owner_name
        FROM follow_ups fu
        LEFT JOIN technicians t ON fu.owner_technician_id=t.id AND t.workspace_id=fu.workspace_id
        WHERE fu.workspace_id=? AND fu.status='open' ORDER BY fu.created_at""",
        (workspace_id,)
    ).fetchall()
    if not fus:
        st.info("No open follow-ups.")
    else:
        for fu in fus:
            owner = fu["owner_name"] or fu["owner_technician_id"]
            st.write(f"**{owner}** · {fu['task'][:60]} · `{fu['work_order_id']}`")
    if navigate_fn and st.button("Open Team follow-ups"):
        navigate_fn("Team follow-ups")
        st.rerun()


def _render_calendar_preview(conn, workspace_id, demo_date):
    st.subheader("Technician calendar")
    orders = conn.execute(
        """SELECT wo.scheduled_start, wo.scheduled_end, wo.status, t.name as tech_name, s.name as site_name
        FROM work_orders wo
        LEFT JOIN technicians t ON wo.technician_id=t.id
        LEFT JOIN sites s ON wo.site_id=s.id
        WHERE wo.workspace_id=? AND wo.service_date=? AND wo.status IN ('scheduled','completed')
        ORDER BY wo.scheduled_start""",
        (workspace_id, demo_date)
    ).fetchall()
    if not orders:
        st.info("No scheduled visits today.")
    else:
        for o in orders:
            status_txt = "✅ Completed" if o["status"] == "completed" else "📅 Scheduled"
            st.write(f"{o['scheduled_start']}  {o['tech_name'] or '—'}  {o['site_name']}  {status_txt}")


def _render_property_lookup(conn, workspace_id):
    st.subheader("Property lookup")
    q = st.text_input("Search by address or property name", key="prop_search_dash")
    if q:
        sites = conn.execute(
            "SELECT * FROM sites WHERE workspace_id=? AND (service_address LIKE ? OR name LIKE ?)",
            (workspace_id, f"%{q}%", f"%{q}%")
        ).fetchall()
        if sites:
            for site in sites:
                st.write(f"**{site['name']}** — {site['service_address']}")
        else:
            st.info("No matching properties.")


def _render_agent_shortcut(conn, workspace_id, name, desc, navigate_fn, nav_target):
    st.subheader(name)
    st.write(desc)
    if navigate_fn and st.button(f"Open {name}", key=f"open_{nav_target.replace(' ','_')}"):
        navigate_fn(nav_target)
        st.rerun()


def _render_incoming(conn, workspace_id, navigate_fn=None):
    # Only show for sample company where inbox has pending messages
    if workspace_id != "COMP-01":
        return
    import json as _json
    from pathlib import Path
    inbox_path = Path(__file__).parent.parent / "bob-starter" / "inbox.json"
    try:
        with open(inbox_path, encoding="utf-8") as f:
            inbox = _json.load(f)
    except Exception:
        return
    pending = [m for m in inbox.get("messages", []) if m["status"] == "awaiting_review"]
    if not pending:
        return

    # Check if already confirmed
    confirmed_sources = {
        row[0] for row in conn.execute(
            "SELECT source_message_id FROM work_orders WHERE workspace_id=? AND source_message_id IS NOT NULL",
            (workspace_id,)
        ).fetchall()
    }
    still_pending = [m for m in pending if m["source_id"] not in confirmed_sources]
    if not still_pending:
        return

    st.divider()
    st.subheader("Incoming requests")
    for msg in still_pending:
        site = conn.execute("SELECT * FROM sites WHERE id=?", (msg["site_id"],)).fetchone()
        site_name = site["name"] if site else msg["site_id"]
        col1, col2 = st.columns([2, 1])
        with col1:
            st.write(f"**{site_name}** · {msg['text'][:60]}")
        with col2:
            if navigate_fn and st.button("Review with Repair Intake Agent",
                                          key=f"intake_{msg['source_id']}"):
                st.session_state["intake_message_id"] = msg["source_id"]
                navigate_fn("Repair Intake Agent")
                st.rerun()
