"""Owner dashboard backed by the active company's operational records."""

import json
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from dashboard_catalog import _get_industry_catalog
from db import workspace_today
from desk_ui import esc, one, path


PAGES = {"", "customize", "orders"}
# Catalog IDs are shared with the original dashboard and saved founder plans.
WIDGETS = {
    "metric_today_visits": "visits", "metric_unassigned": "unassigned",
    "metric_completed": "finished", "daily_figures": "results",
    "technician_calendar": "calendar", "agent_intake": "shortcut",
}
TOOLS = {
    "team_follow_ups": "follow-ups", "technician_calendar": "calendar",
    "property_lookup": "customers", "agent_intake": "intake", "agent_regional": "equipment",
    "stock_supplier": "stock", "daily_figures": "daily", "agent_catalog": "agents",
    "knowledge_base": "knowledge",
}
COMPLETED_IN_DAY = "julianday(wo.completed_at) >= julianday(?) AND julianday(wo.completed_at) < julianday(?)"
FILTERS = {
    "today": ("Today's visits", "wo.service_date=? AND wo.status IN ('scheduled','completed','unassigned')"),
    "unassigned": ("Unassigned work orders", "wo.status='unassigned'"),
    "completed": ("Completed today", "wo.status='completed' AND " + COMPLETED_IN_DAY),
    "booked": ("Scheduled today", "wo.status='scheduled' AND wo.service_date=?"),
    "today-unassigned": ("Awaiting assignment today", "wo.status='unassigned' AND wo.service_date=?"),
    "today-complete": ("Completed visits on today's schedule", "wo.status='completed' AND wo.service_date=?"),
}


def day_bounds(day, company):
    zone = ZoneInfo(company["timezone"])
    return tuple(datetime.combine(d, time.min, zone).isoformat() for d in (day, day + timedelta(days=1)))


def tool_url(ws, item):
    for metric, key in [("metric_today_visits", "today"), ("metric_unassigned", "unassigned"),
                        ("metric_completed", "completed")]:
        if item == metric:
            return path(ws, "orders", filter=key)
    return path(ws, TOOLS.get(item, "agents"))


def layout(conn, ws):
    row = conn.execute("SELECT item_ids FROM dashboard_layout WHERE workspace_id=?", (ws,)).fetchone()
    return json.loads(row["item_ids"]) if row else []


def overview(conn, ws):
    from desk_jobs import overview_ticket

    company = conn.execute("SELECT * FROM workspaces WHERE id=?", (ws,)).fetchone()
    day = workspace_today(company)
    iso = day.isoformat()
    totals = conn.execute(
        f"""SELECT count(*) FILTER (WHERE service_date=? AND status IN ('scheduled','completed','unassigned')) AS visits,
           count(*) FILTER (WHERE status='unassigned') AS unassigned,
           count(*) FILTER (WHERE status='completed' AND {COMPLETED_IN_DAY}) AS completed,
           count(*) FILTER (WHERE service_date=? AND status='unassigned') AS queue_today,
           count(*) FILTER (WHERE service_date=? AND status='completed') AS completed_visits
           FROM work_orders wo WHERE workspace_id=?""", (iso, *day_bounds(day,company), iso, iso, ws),
    ).fetchone()
    bookings = [dict(r) for r in conn.execute(
        """SELECT wo.id, coalesce(wo.scheduled_start,'—') AS time, coalesce(s.name,'Site pending') AS site,
           coalesce(t.name,'Technician pending') AS technician,
           CASE wo.status WHEN 'scheduled' THEN 'Scheduled' ELSE 'Completed' END AS status
           FROM work_orders wo LEFT JOIN sites s ON s.id=wo.site_id AND s.workspace_id=wo.workspace_id
           LEFT JOIN technicians t ON t.id=wo.technician_id AND t.workspace_id=wo.workspace_id
           WHERE wo.workspace_id=? AND wo.service_date=? AND wo.status IN ('completed','scheduled')
           ORDER BY wo.scheduled_start, wo.id""", (ws, iso),
    )]
    ledger = {"demo_date": iso, "currency": "CAD"}
    for table in ("receipts", "trips"):
        ledger[table] = [dict(r) for r in conn.execute(
            f"SELECT * FROM {table} WHERE workspace_id=? AND date BETWEEN ? AND ? ORDER BY date,id",
            (ws, (day - timedelta(days=7)).isoformat(), iso),
        )]
    catalog = {item["id"]: item["label"] for item in _get_industry_catalog(conn, ws)}
    pins = [key for key in layout(conn, ws) if key in catalog]
    labels = {WIDGETS.get(key, key): label for key, label in catalog.items()}
    urls = {WIDGETS.get(key, key): tool_url(ws, key) for key in catalog}
    for key in ("today-complete", "today-unassigned", "booked"):
        urls[key] = path(ws, "orders", filter=key)
    pending = conn.execute("SELECT count(*) FROM follow_ups WHERE workspace_id=? AND status='open'", (ws,)).fetchone()[0]
    primary = [f'<a class="outline" href="{esc(tool_url(ws, key))}">{esc(catalog[key])}'
               + (f" ({pending})" if key == "team_follow_ups" else "") + '</a>'
               for key in pins if key not in WIDGETS]
    visits = totals["visits"]
    queue = totals["queue_today"]
    complete = totals["completed_visits"]
    snapshot = {
        "layout": [WIDGETS.get(key, key) for key in pins],
        "counts": {key: totals[key] for key in ("visits", "unassigned", "completed")},
        "statusCounts": {"scheduled": visits - queue - complete, "completed": complete, "unassigned": queue},
        "bookings": bookings, "blank": not (ledger["receipts"] or ledger["trips"]),
        "ticket": overview_ticket(conn, ws),
    }
    data = json.dumps({"ledger": ledger, "snapshot": snapshot, "urls": urls, "labels": labels,
                       "calendar": path(ws, "calendar")}).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    next_visit = next((v for v in bookings if v["status"] == "Scheduled"), None)
    brief = (f"On the schedule · {next_visit['time']} · {next_visit['technician']} at {next_visit['site']}"
             if next_visit else "No visits scheduled for the rest of the day.")
    scope = "Toronto sample" if company["is_sample"] else company["name"]
    pinned = '<div class="workspace-actions desk-pins">' + ''.join(primary) + '</div>' if primary and any(key in WIDGETS for key in pins) else ''
    return "Dispatch desk", f"""
      <div class="overview-heading"><div class="overview-heading-copy"><h2>Dispatch desk</h2>
      <p class="context">{day:%A, %B} {day.day}, {day.year} · {esc(scope)}</p>
      <p class="shift-brief">{esc(brief)}</p></div>
      <a class="outline" id="maple-personalize" href="{path(ws,'customize')}">Customize dashboard</a></div>
      <div id="maple-overview"></div>{pinned}
      <script id="desk-data" type="application/json">{data}</script>"""


def customize(conn, ws):
    selected = layout(conn, ws)
    catalog = {item["id"]: item["label"] for item in _get_industry_catalog(conn, ws)}
    options = []
    for key in dict.fromkeys([*selected, *catalog]):
        if key not in catalog:
            continue
        label = esc(catalog[key])
        options.append(f"""<li><label><input type="checkbox" name="pin" value="{esc(key)}"
            {'checked' if key in selected else ''}> {label}</label>
            <button type="button" class="outline" data-move="-1" aria-label="Move {label} up">↑</button>
            <button type="button" class="outline" data-move="1" aria-label="Move {label} down">↓</button></li>""")
    return "Customize dashboard", f"""<p class="context">Select what appears on your desk. Use the arrows to change the order within each group.</p>
        <form method="post" class="box desk-preferences"><ul class="pin-order">{''.join(options)}</ul>
        <button class="action">Save dashboard</button></form>"""


def orders(conn, ws, q):
    key = one(q, "filter", "today")
    if key not in FILTERS:
        raise ValueError("Choose a work order filter from the dashboard.")
    name, condition = FILTERS[key]
    company = conn.execute("SELECT * FROM workspaces WHERE id=?", (ws,)).fetchone()
    day = workspace_today(company)
    if key == "completed":
        args = (ws, *day_bounds(day, company))
    else:
        args = (ws, day.isoformat()) if "?" in condition else (ws,)
    rows = conn.execute(f"""SELECT wo.*,s.name AS site FROM work_orders wo LEFT JOIN sites s
                   ON wo.site_id=s.id AND wo.workspace_id=s.workspace_id
                   WHERE wo.workspace_id=? AND {condition} ORDER BY wo.service_date, wo.scheduled_start, wo.id""", args)
    entries = ''.join(f"""<a class="entry desk-record" href="{esc(path(ws, 'calendar', order=r['id']))}">
                  <strong>{esc(r['id'])} · {esc(r['site'] or 'Site pending')}</strong>
                  <span>{esc(r['reported_symptom'])} · {esc(r['status'].title())}</span></a>""" for r in rows)
    return name, '<div class="box stack">' + (entries or '<p>No matching work orders.</p>') + '</div>'


def show(conn, ws, page, q):
    if page == "customize":
        return customize(conn, ws)
    if page == "orders":
        return orders(conn, ws, q)
    return overview(conn, ws)


def submit(conn, ws, page, fields):
    if page != "customize":
        raise ValueError("This page does not accept changes.")
    pins = list(dict.fromkeys(fields.get("pin", [])))
    catalog = {item["id"] for item in _get_industry_catalog(conn, ws)}
    if any(key not in catalog for key in pins):
        raise ValueError("Select a tool available in this workspace.")
    conn.execute("""INSERT INTO dashboard_layout(workspace_id,item_ids) VALUES(?,?)
        ON CONFLICT(workspace_id) DO UPDATE SET item_ids=excluded.item_ids, updated_at=datetime('now')""",
                 (ws, json.dumps(pins)))
    return path(ws)
