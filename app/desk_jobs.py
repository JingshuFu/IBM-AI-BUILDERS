"""Repair service desk pages for the standalone workspace."""
import hashlib
import json
import re
from datetime import date, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from calendar_view import validate_appointment
from db import INBOX_JSON, workspace_today
from desk_ui import esc, one, path
from intake_agent import IntakeDraft, _apply_clarification, _build_draft, _confirm_order, find_source_order
from workflows import PHOTO_RULE


PAGES = {"intake", "calendar", "follow-ups", "workflows"}


def init_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS intake_drafts (
            workspace_id TEXT NOT NULL REFERENCES workspaces(id),
            source_id TEXT NOT NULL,
            channel TEXT NOT NULL,
            original TEXT NOT NULL,
            site_id TEXT NOT NULL,
            draft_json TEXT NOT NULL,
            replies TEXT NOT NULL DEFAULT '[]',
            revision INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (workspace_id, source_id)
        )
    """)


def _form(ws, page, action, body, **hidden):
    hidden["action"] = action
    inputs = "".join(f'<input type="hidden" name="{k}" value="{esc(v)}">' for k, v in hidden.items())
    return f'<form class="stack" method="post" action="{esc(path(ws, page))}">{inputs}{body}</form>'


def _field(label, control):
    return f'<label class="field"><span>{esc(label)}</span>{control}</label>'


def _options(rows, selected=None):
    return "".join(f'<option value="{esc(value)}"{" selected" if value == selected else ""}>'
                   f'{esc(label)}</option>' for value, label in rows)


def _button(label):
    return f'<button class="action" type="submit">{esc(label)}</button>'


def _link(ws, page, label, **q):
    return f'<a class="outline" href="{esc(path(ws, page, **q))}">{esc(label)}</a>'


def _box(title, content):
    return f'<section class="box stack"><h2>{esc(title)}</h2>{content}</section>'


def _empty(message):
    return f'<p class="context">{esc(message)}</p>'


def _required(fields, name, label):
    value = one(fields, name).strip()
    if not value:
        raise ValueError(f"{label} is required.")
    return value


def _date(value):
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("Enter a valid service date.") from None
    return parsed.isoformat()


def _time(value):
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
        raise ValueError("Enter a valid time in HH:MM format.")
    return value


def _work_order(conn, ws, order_id):
    row = conn.execute("""SELECT wo.*, s.name AS site_name, t.name AS tech_name
        FROM work_orders wo LEFT JOIN sites s ON s.id=wo.site_id AND s.workspace_id=wo.workspace_id
        LEFT JOIN technicians t ON t.id=wo.technician_id AND t.workspace_id=wo.workspace_id
        WHERE wo.workspace_id=? AND wo.id=?""", (ws, order_id)).fetchone()
    if not row:
        raise ValueError("Work order not found in this company.")
    return row


def _sample(ws):
    if ws == "COMP-01":
        with INBOX_JSON.open(encoding="utf-8") as f:
            return json.load(f)
    return None


def _records(conn, ws, site_id):
    site = conn.execute("SELECT * FROM sites WHERE workspace_id=? AND id=?", (ws, site_id)).fetchone()
    if not site:
        raise ValueError("Choose a property belonging to this company.")
    appliances = conn.execute("SELECT * FROM appliances WHERE workspace_id=? AND site_id=? ORDER BY id",
                              (ws, site_id)).fetchall()
    notes = conn.execute("""SELECT * FROM source_notes WHERE workspace_id=? AND
        (site_id=? OR work_order_id IN (SELECT id FROM work_orders WHERE workspace_id=? AND site_id=?))
        ORDER BY created_at DESC, id""", (ws, site_id, ws, site_id)).fetchall()
    knowledge = conn.execute("""SELECT * FROM knowledge_entries WHERE workspace_id=? AND status='approved'
        AND (site_id=? OR site_id IS NULL) ORDER BY created_at DESC, id""", (ws, site_id)).fetchall()
    return site, appliances, notes, knowledge


def _draft_row(conn, ws, source):
    row = conn.execute("SELECT * FROM intake_drafts WHERE workspace_id=? AND source_id=?", (ws, source)).fetchone()
    if not row:
        raise ValueError("This intake draft could not be found.")
    return row


def _prepare(conn, ws, f):
    sample = _sample(ws)
    if one(f, "source") == "MSG-101" and sample:
        msg = sample["messages"][0]
        source, original, channel, site_id = msg["source_id"], msg["text"], msg["channel"], msg["site_id"]
    else:
        original = _required(f, "note", "Customer request")
        site_id = _required(f, "site", "Property")
        channel = one(f, "channel", "Note")
        if channel not in {"Phone", "SMS", "Email", "Note"}:
            raise ValueError("Choose a valid intake channel.")
        digest = hashlib.sha256(f"{site_id}\0{original}".encode()).hexdigest()[:20].upper()
        source = f"NOTE-{digest}"
        msg = {"source_id": source, "text": original, "channel": channel, "site_id": site_id}
    existing = find_source_order(conn, ws, source)
    if existing:
        return path(ws, "intake", order=existing["id"])
    exists = conn.execute("SELECT 1 FROM intake_drafts WHERE workspace_id=? AND source_id=?", (ws, source)).fetchone()
    if not exists:
        _, aps, notes, kb = _records(conn, ws, site_id)
        draft = _build_draft(conn, ws, msg, site_id, aps, notes, kb)
        conn.execute("""INSERT INTO intake_drafts(workspace_id,source_id,original,channel,site_id,draft_json)
            VALUES(?,?,?,?,?,?) ON CONFLICT(workspace_id,source_id) DO NOTHING""",
                     (ws, source, original, channel, site_id, draft.model_dump_json()))
    return path(ws, "intake", draft=source)


def _intake_submit(conn, ws, f):
    action = one(f, "action")
    source = _required(f, "source", "Draft")
    row = _draft_row(conn, ws, source)
    existing = find_source_order(conn, ws, source)
    if existing:
        return path(ws, "intake", order=existing["id"])
    if str(row["revision"]) != one(f, "revision"):
        raise ValueError("This draft changed. Reopen it and review the latest version.")
    draft = IntakeDraft.model_validate_json(row["draft_json"])
    _, appliances, notes, _ = _records(conn, ws, row["site_id"])
    if action in {"clarify", "sample_reply"}:
        if action == "sample_reply" and source == "MSG-101" and _sample(ws):
            reply = _sample(ws)["call_examples"][0]["turns"][-1]["text"]
        elif action == "clarify":
            reply = _required(f, "reply", "Customer reply")
        else:
            raise ValueError("Sample reply unavailable.")
        revised = _apply_clarification(conn, ws, draft, reply, appliances, notes)
        history = json.loads(row["replies"])
        history.append(reply)
        conn.execute("""UPDATE intake_drafts SET draft_json=?, replies=?, revision=revision+1
            WHERE workspace_id=? AND source_id=?""", (revised.model_dump_json(), json.dumps(history), ws, source))
        return path(ws, "intake", draft=source)
    if action != "confirm":
        raise ValueError("Unknown intake action.")
    ap_id = _required(f, "appliance", "Reviewed appliance")
    appliance = next((ap for ap in appliances if ap["id"] == ap_id), None)
    if not appliance:
        raise ValueError("Choose an appliance at this property.")
    if not _latest_workflow(conn, ws):
        raise ValueError("Save a repair visit workflow before confirming a work order.")
    symptom = _required(f, "symptom", "Reported symptom")
    day = _date(_required(f, "date", "Service date"))
    access = _time(_required(f, "access", "Earliest access"))
    # Keep the agent's proposed fields intact; the reviewer's equipment selection governs the photo rule.
    draft.model_photo_pending = not appliance["model"]
    order = _confirm_order(conn, ws, {"text": row["original"]}, source, symptom, access, day,
                           ap_id, row["site_id"], draft, commit=False, service_date_override=day)
    return path(ws, "intake", order=order)


def _order_summary(conn, ws, order):
    summary = _box(f"Work order {order['id']}", f'<h3>{esc(order["site_name"] or order["site_id"])}</h3>'
                f'<p>{esc(order["reported_symptom"] or "Service visit")}</p>'
                f'<p class="context">{esc(order["status"])} · {esc(order["workflow_id"])} · '
                f'{esc(order["service_date"] or "Date pending")}</p>'
                + _link(ws, "calendar", "Open dispatch and field report", order=order["id"])
                + _link(ws, "follow-ups", "View linked follow-ups", order=order["id"]))
    source = order["source_message_id"]
    if not source:
        return summary
    row = conn.execute("SELECT * FROM intake_drafts WHERE workspace_id=? AND source_id=?", (ws, source)).fetchone()
    body = _empty(f'{source} · {order["review_decision"] or "Reviewed"}')
    if row:
        draft = IntakeDraft.model_validate_json(row["draft_json"])
        body += f'<blockquote>{esc(row["original"])}</blockquote>'
        body += "".join(f'<p>Customer reply · {esc(reply)}</p>' for reply in json.loads(row["replies"]))
        body += _empty("Model-assisted extraction" if draft.ai_generated else "Template extraction")
        body += f'<p>Proposed symptom · {esc(draft.reported_symptom)}</p>'
        if draft.cited_source_ids:
            body += _empty("Retrieved evidence · " + ", ".join(draft.cited_source_ids))
    return summary + _box("Intake record", body)


def _review(conn, ws, row):
    draft = IntakeDraft.model_validate_json(row["draft_json"])
    site, aps, notes, kb = _records(conn, ws, row["site_id"])
    src = row["source_id"]
    hidden = {"source": src, "revision": row["revision"]}
    history = "".join(f'<p class="entry">{esc(reply)}</p>' for reply in json.loads(row["replies"]))
    original = f'<p class="context">{esc(src)} · {esc(row["channel"])}</p><p>{esc(row["original"])}</p>{history}'
    cited = set(draft.cited_source_ids)
    refs = "".join(f'<li><strong>{esc(record["id"])}</strong> · {esc(record["text"])}</li>'
                   for record in [*notes, *kb] if record["id"] in cited)
    evidence = _box("Source records", original + (f'<ul>{refs}</ul>' if refs else ''))
    mode = "Model-assisted extraction" if draft.ai_generated else "Template extraction"
    gaps = ", ".join(key.replace("_", " ") for key in draft.missing_info)
    detail = _empty(f"{mode} · {site['name']}") + (f'<p>Still needed: {esc(gaps)}.</p>' if gaps else '')
    if draft.suggested_question:
        detail += f'<blockquote>{esc(draft.suggested_question)}</blockquote>'
    detail += _form(ws, "intake", "clarify", _field("Customer reply", '<textarea name="reply" required></textarea>')
                    + _button("Apply reply to draft"), **hidden)
    if ws == "COMP-01" and src == "MSG-101" and not history:
        detail += _form(ws, "intake", "sample_reply", _button("Use sample call reply"), **hidden)
    opts = _options([("", "Select appliance"), *((ap["id"], f'{ap["type"]} · {ap["location"] or ap["id"]}')
                   for ap in aps)], draft.appliance_id)
    controls = (_field("Appliance", f'<select name="appliance" required>{opts}</select>')
                + _field("Reported symptom", f'<input name="symptom" value="{esc(draft.reported_symptom)}" required>')
                + _field("Service date", f'<input name="date" type="date" value="{esc(draft.requested_date or "")}" required>')
                + _field("Earliest access", f'<input name="access" type="time" value="{esc(draft.earliest_access or "")}" required>')
                + _button("Confirm work order"))
    review = _form(ws, "intake", "confirm", controls, **hidden) if aps else _empty("Add an appliance at this property to confirm a work order.")
    return evidence + '<div class="cols">' + _box("Clarify request", detail) + _box("Human review", review) + '</div>'


def _intake(conn, ws, q):
    if one(q, "order"):
        return _order_summary(conn, ws, _work_order(conn, ws, one(q, "order"))) + _link(ws, "intake", "Back to intake")
    source = one(q, "draft") or one(q, "source")
    if source:
        existing = find_source_order(conn, ws, source)
        if existing:
            return _order_summary(conn, ws, _work_order(conn, ws, existing["id"]))
        row = conn.execute("SELECT * FROM intake_drafts WHERE workspace_id=? AND source_id=?", (ws, source)).fetchone()
        if row:
            return _review(conn, ws, row)
        if not (_sample(ws) and source == "MSG-101"):
            raise ValueError("Request not found in this company.")
    sample = _sample(ws)
    parts = []
    if sample:
        msg = sample["messages"][0]
        parts.append(_box("Incoming request", _empty(f'{msg["source_id"]} · {msg["channel"]} · Cedar Duplex')
                          + f'<p>{esc(msg["text"])}</p>' + _form(ws, "intake", "prepare",
                          _button("Open intake draft"), source=msg["source_id"])))
    sites = conn.execute("""SELECT s.id,s.name,c.name AS customer FROM sites s LEFT JOIN customers c
        ON c.id=s.customer_id AND c.workspace_id=s.workspace_id WHERE s.workspace_id=? ORDER BY s.name""",
                         (ws,)).fetchall()
    if sites:
        options = _options([("", "Select customer and property"), *((s["id"], f'{s["customer"] or ""} · {s["name"]}') for s in sites)])
        channel_options = _options([(c, c) for c in ("Phone", "SMS", "Email", "Note")], "Note")
        form = (_field("Customer and property", f'<select name="site" required>{options}</select>')
                + _field("Request channel", f'<select name="channel">{channel_options}</select>')
                + _field("Original customer request", '<textarea name="note" required></textarea>') + _button("Prepare intake draft"))
        parts.append(_box("New service request", _form(ws, "intake", "prepare", form)))
    else:
        parts.append(_box("New service request", _empty("Add a customer and property to this workspace to start intake.")
                          + _link(ws, "import", "Import customer and equipment records")))
    rows = conn.execute("SELECT source_id,original FROM intake_drafts WHERE workspace_id=? ORDER BY rowid DESC", (ws,)).fetchall()
    if rows:
        parts.append(_box("Recent requests", "".join(_link(ws, "intake", r["original"], draft=r["source_id"]) for r in rows)))
    return '<div class="cols">' + "".join(parts) + '</div>'


def overview_ticket(conn, ws):
    pending = conn.execute("""SELECT d.* FROM intake_drafts d WHERE d.workspace_id=?
        AND NOT EXISTS (SELECT 1 FROM work_orders wo WHERE wo.workspace_id=d.workspace_id
        AND (wo.source_message_id=d.source_id OR (d.workspace_id='COMP-01' AND d.source_id='MSG-101'
        AND wo.source_message_id='CALL-101'))) ORDER BY d.rowid DESC LIMIT 1""", (ws,)).fetchone()
    if pending:
        draft = IntakeDraft.model_validate_json(pending["draft_json"])
        return dict(ref=pending["source_id"], title=draft.reported_symptom or pending["original"],
                    status="In review", caption="Customer request and retrieved service history",
                    label="Review draft", action=path(ws, "intake", draft=pending["source_id"]))
    sample = _sample(ws)
    if sample and not find_source_order(conn, ws, "MSG-101"):
        msg = sample["messages"][0]
        return dict(ref=msg["source_id"], title=msg["text"], status="Awaiting review",
                    caption="Cedar Duplex · SMS", label="Open request", action=path(ws, "intake", source=msg["source_id"]))
    order = conn.execute("""SELECT * FROM work_orders WHERE workspace_id=? AND source_message_id IS NOT NULL
        ORDER BY reviewed_at DESC, rowid DESC LIMIT 1""", (ws,)).fetchone()
    if order:
        return dict(ref=order["id"], title=order["reported_symptom"] or "Service request", status=order["status"],
                    caption=order["source_message_id"], label="Open work order", action=path(ws, "calendar", order=order["id"]))
    return dict(ref="", title="No incoming requests", status="Ready", caption="Start with a customer service request.",
                label="Open intake", action=path(ws, "intake"))


def _techs(conn, ws):
    return conn.execute("SELECT id,name FROM technicians WHERE workspace_id=? ORDER BY name", (ws,)).fetchall()


def _travel(conn, ws, origin, destination):
    row = conn.execute("""SELECT minutes FROM travel_estimates WHERE workspace_id=?
        AND from_site_id=? AND to_site_id=? ORDER BY id DESC LIMIT 1""", (ws, origin, destination)).fetchone()
    return row["minutes"] if row else 0


def _minutes(time):
    return int(time[:2]) * 60 + int(time[3:])


def _schedule(conn, ws, order, f):
    if order["status"] not in {"unassigned", "scheduled"}:
        raise ValueError("Only an open work order can be dispatched.")
    tech = _required(f, "technician", "Technician")
    if not any(t["id"] == tech for t in _techs(conn, ws)):
        raise ValueError("Choose a technician in this company.")
    day = _date(one(f, "date"))
    start, end = _time(one(f, "start")), _time(one(f, "end"))
    shifts = conn.execute("""SELECT * FROM shifts WHERE workspace_id=? AND technician_id=?
        AND date=? ORDER BY start_time""", (ws, tech, day)).fetchall()
    shift = next((s for s in shifts if s["start_time"] <= start and end <= s["end_time"]), shifts[0] if shifts else None)
    booked = conn.execute("""SELECT * FROM work_orders WHERE workspace_id=? AND technician_id=?
        AND service_date=? AND id<>? AND status IN ('scheduled','completed')
        AND scheduled_start IS NOT NULL AND scheduled_end IS NOT NULL ORDER BY scheduled_start""",
                          (ws, tech, day, order["id"])).fetchall()
    errors = validate_appointment(tech_id=tech, service_date=day, start_time=start, end_time=end,
                                  shift=shift, existing_orders=booked, travel_minutes=None,
                                  earliest_access=order["earliest_access"])
    before = next((b for b in reversed(booked) if b["scheduled_end"] <= start), None)
    after = next((b for b in booked if b["scheduled_start"] >= end), None)
    if before:
        travel = _travel(conn, ws, before["site_id"], order["site_id"])
        if _minutes(start) - _minutes(before["scheduled_end"]) < travel:
            errors.append(f"Allow {travel} minutes of travel from {before['id']}.")
    if after:
        travel = _travel(conn, ws, order["site_id"], after["site_id"])
        if _minutes(after["scheduled_start"]) - _minutes(end) < travel:
            errors.append(f"Allow {travel} minutes of travel to {after['id']}.")
    if errors:
        raise ValueError(" ".join(errors))
    conn.execute("""UPDATE work_orders SET status='scheduled',technician_id=?,service_date=?,
        scheduled_start=?,scheduled_end=? WHERE workspace_id=? AND id=?""", (tech, day, start, end, ws, order["id"]))


def _field_report(conn, ws, order, f):
    if order["status"] == "completed" and order["field_note_id"]:
        return
    if order["status"] != "scheduled":
        raise ValueError("Assign this work order before completing a visit.")
    findings = _required(f, "findings", "Visit findings")
    outcome = _required(f, "outcome", "Outcome")
    try:
        minutes = int(one(f, "minutes"))
    except ValueError:
        raise ValueError("Enter the number of minutes worked.") from None
    if not 0 <= minutes <= 1440:
        raise ValueError("Enter between 0 and 1440 minutes.")
    material = one(f, "materials").strip()
    materials = json.dumps([{"item": material, "quantity": 1}]) if material else None
    note_id = f"NOTE-{uuid4().hex[:12].upper()}"
    workspace = conn.execute("SELECT timezone,demo_date FROM workspaces WHERE id=?", (ws,)).fetchone()
    local_now = datetime.now(ZoneInfo(workspace["timezone"]))
    if workspace["demo_date"]:
        local_now = datetime.combine(workspace_today(workspace), local_now.time(), tzinfo=local_now.tzinfo)
    timestamp = local_now.isoformat(timespec="seconds")
    conn.execute("""INSERT INTO source_notes(id,workspace_id,work_order_id,site_id,author_technician_id,
        author_role,text,created_at) VALUES(?,?,?,?,?,'Assigned technician',?,?)""",
                 (note_id, ws, order["id"], order["site_id"], order["technician_id"], findings, timestamp))
    conn.execute("""UPDATE work_orders SET status='completed',completed_at=?,
        outcome=?,actual_minutes=?,materials_used=?,field_note_id=? WHERE workspace_id=? AND id=?""",
                 (timestamp, outcome, minutes, materials, note_id, ws, order["id"]))


def _calendar_submit(conn, ws, f):
    action = one(f, "action")
    if action == "add_shift":
        day = _date(one(f, "date"))
        start, end = _time(one(f, "start")), _time(one(f, "end"))
        if start >= end:
            raise ValueError("The shift must end after it starts.")
        tech = one(f, "technician")
        if tech:
            if not any(t["id"] == tech for t in _techs(conn, ws)):
                raise ValueError("Choose a technician from this company.")
        else:
            name = _required(f, "name", "New technician name")
            existing = conn.execute("SELECT id FROM technicians WHERE workspace_id=? AND name=? COLLATE NOCASE",
                                    (ws, name)).fetchone()
            tech = existing["id"] if existing else "TECH-" + uuid4().hex[:12].upper()
            if not existing:
                conn.execute("INSERT INTO technicians(id,workspace_id,name,role) VALUES(?,?,?,'Technician')", (tech, ws, name))
        overlap = conn.execute("""SELECT start_time,end_time FROM shifts WHERE workspace_id=? AND technician_id=?
            AND date=? AND start_time<? AND end_time>?""", (ws, tech, day, end, start)).fetchone()
        if overlap and (overlap["start_time"], overlap["end_time"]) != (start, end):
            raise ValueError("This technician already has a shift overlapping these times.")
        if not overlap:
            conn.execute("""INSERT INTO shifts(workspace_id,technician_id,date,start_time,end_time)
                VALUES(?,?,?,?,?)""", (ws, tech, day, start, end))
        return path(ws, "calendar", date=day)
    order = _work_order(conn, ws, _required(f, "order", "Work order"))
    if action == "schedule":
        _schedule(conn, ws, order, f)
    elif action == "report":
        _field_report(conn, ws, order, f)
    else:
        raise ValueError("Unknown dispatch action.")
    return path(ws, "calendar", order=order["id"])


def _calendar(conn, ws, q):
    chosen = one(q, "order")
    order = _work_order(conn, ws, chosen) if chosen else None
    workspace = conn.execute("SELECT demo_date,timezone FROM workspaces WHERE id=?", (ws,)).fetchone()
    day = _date(one(q, "date") or (order["service_date"] if order else None) or workspace_today(workspace).isoformat())
    rows = conn.execute("""SELECT wo.*,s.name AS site_name,t.name AS tech_name FROM work_orders wo
        LEFT JOIN sites s ON s.workspace_id=wo.workspace_id AND s.id=wo.site_id
        LEFT JOIN technicians t ON t.workspace_id=wo.workspace_id AND t.id=wo.technician_id
        WHERE wo.workspace_id=? AND (wo.service_date=? OR wo.status='unassigned')
        ORDER BY wo.scheduled_start IS NOT NULL, wo.scheduled_start, wo.id""", (ws, day)).fetchall()
    dates = f'<form class="field" method="get" action="{esc(path(ws,"calendar"))}">' + _field("Service date",
        f'<input name="date" type="date" value="{esc(day)}" required>') + _button("View day") + '</form>'
    shifts = conn.execute("""SELECT s.start_time,s.end_time,t.name FROM shifts s JOIN technicians t
        ON t.id=s.technician_id AND t.workspace_id=s.workspace_id WHERE s.workspace_id=? AND s.date=?
        ORDER BY s.start_time""", (ws, day)).fetchall()
    roster = "".join(f'<p class="entry">{esc(s["name"])} · {esc(s["start_time"])}–{esc(s["end_time"])}</p>' for s in shifts)
    techs = _techs(conn, ws)
    team_options = _options([("", "Add new technician"), *((t["id"], t["name"]) for t in techs)])
    shift_fields = (_field("Technician", f'<select name="technician">{team_options}</select>')
                    + _field("Name for new technician", '<input name="name">')
                    + _field("Shift date", f'<input type="date" name="date" value="{esc(day)}" required>')
                    + _field("Shift starts", '<input type="time" name="start" required>')
                    + _field("Shift ends", '<input type="time" name="end" required>') + _button("Save shift"))
    shift_form = '<details><summary>Add technician shift</summary>' + _form(ws, "calendar", "add_shift", shift_fields) + '</details>'
    listing = "".join(f'<div class="entry">{_link(ws,"calendar",r["id"]+" · "+(r["site_name"] or r["site_id"]),order=r["id"])}'
                      f'<span>{esc(r["scheduled_start"] or r["status"])} · {esc(r["tech_name"] or "Unassigned")}</span></div>'
                      for r in rows)
    summary = '<div class="cols">' + _box("Dispatch board", dates + (listing or _empty("No appointments or unassigned orders."))) + _box("Technician shifts", (roster or _empty("No shifts for this date.")) + shift_form) + '</div>'
    if order is None:
        return summary
    key = order["id"]
    header = _box(f"Work order {key}", f'<h3>{esc(order["site_name"] or order["site_id"])}</h3>'
                  f'<p>{esc(order["reported_symptom"] or "Service visit")}</p>'
                  + _empty(f'{order["status"]} · Earliest access {order["earliest_access"] or "unrecorded"}')
                  + _link(ws, "follow-ups", "Linked follow-ups", order=key))
    if order["status"] in {"unassigned", "scheduled"}:
        options = _options([("", "Select technician"), *((t["id"], t["name"]) for t in techs)], order["technician_id"])
        controls = (_field("Technician", f'<select name="technician" required>{options}</select>')
                    + _field("Visit date", f'<input type="date" name="date" value="{esc(day)}" required>')
                    + _field("Start time", f'<input type="time" name="start" value="{esc(order["scheduled_start"] or "")}" required>')
                    + _field("End time", f'<input type="time" name="end" value="{esc(order["scheduled_end"] or "")}" required>')
                    + _button("Save appointment"))
        detail = _box("Schedule visit", _form(ws, "calendar", "schedule", controls, order=key)) if techs else _box("Schedule visit", _empty("Add a technician and shift to assign this visit."))
    else:
        detail = ""
    if order["status"] == "scheduled":
        controls = (_field("Findings and work done", '<textarea name="findings" required></textarea>')
                    + _field("Minutes worked", '<input type="number" name="minutes" min="0" max="1440" required>')
                    + _field("Materials used", '<input name="materials">')
                    + _field("Outcome or next action", '<input name="outcome" required>') + _button("Complete visit"))
        detail += _box("Field report", _form(ws, "calendar", "report", controls, order=key))
    elif order["status"] == "completed":
        note = conn.execute("SELECT text FROM source_notes WHERE workspace_id=? AND id=?", (ws, order["field_note_id"])).fetchone()
        detail += _box("Visit outcome", f'<p>{esc(order["outcome"] or "No outcome recorded")}</p>'
                       + (f'<p>{esc(note["text"])}</p>' if note else '')
                       + _empty(f'{order["actual_minutes"] or 0} minutes · {order["field_note_id"] or "No attached note"}'))
    return header + '<div class="cols">' + detail + '</div>' + summary


def _follow_ups(conn, ws, q):
    order, owner = one(q, "order"), one(q, "owner")
    if order:
        _work_order(conn, ws, order)
    params = [ws]
    filters = ["fu.workspace_id=?"]
    if order:
        filters.append("fu.work_order_id=?")
        params.append(order)
    if owner:
        filters.append("fu.owner_technician_id=?")
        params.append(owner)
    rows = conn.execute("""SELECT fu.*,t.name AS owner_name,sn.text AS source_text FROM follow_ups fu
        LEFT JOIN technicians t ON t.id=fu.owner_technician_id AND t.workspace_id=fu.workspace_id
        LEFT JOIN source_notes sn ON sn.id=fu.source_note_id AND sn.workspace_id=fu.workspace_id
        WHERE """ + " AND ".join(filters) + " ORDER BY fu.status='open' DESC,fu.created_at,fu.id", params).fetchall()
    owner_options = _options([("", "All owners"), *((t["id"], t["name"]) for t in _techs(conn, ws))], owner)
    order_filter = f'<input type="hidden" name="order" value="{esc(order)}">' if order else ""
    controls = (f'<form class="field" method="get" action="{esc(path(ws,"follow-ups"))}">{order_filter}'
                + _field("Assigned to", f'<select name="owner">{owner_options}</select>') + _button("Filter") + '</form>')
    if order:
        controls += _link(ws, "follow-ups", "Show all work orders")
    entries = []
    for r in rows:
        body = _empty(f'{r["id"]} · {r["status"]} · {r["owner_name"] or r["owner_technician_id"]}')
        body += _link(ws, "calendar", r["work_order_id"], order=r["work_order_id"])
        if r["source_text"]:
            body += f'<p>{esc(r["source_text"])}</p>' + _empty(r["source_note_id"])
        if r["status"] == "open":
            body += _form(ws, "follow-ups", "complete_task", _button("Mark done"), task=r["id"], order=order, owner=owner)
        entries.append(_box(r["task"], body))
    return _box("Team follow-ups", controls) + ('<div class="cols">' + ''.join(entries) + '</div>' if entries else _empty("No follow-ups for this selection."))


def _follow_submit(conn, ws, f):
    if one(f, "action") != "complete_task":
        raise ValueError("Unknown follow-up action.")
    task = _required(f, "task", "Follow-up")
    row = conn.execute("SELECT id FROM follow_ups WHERE workspace_id=? AND id=?", (ws, task)).fetchone()
    if not row:
        raise ValueError("Follow-up not found in this company.")
    conn.execute("UPDATE follow_ups SET status='done' WHERE id=? AND workspace_id=? AND status='open'", (task, ws))
    filters = {key: one(f, key) for key in ("order", "owner") if one(f, key)}
    return path(ws, "follow-ups", **filters)


def _latest_workflow(conn, ws):
    return conn.execute("""SELECT * FROM workflows WHERE workspace_id=? AND id GLOB 'VISIT-v[0-9]*'
        ORDER BY CAST(SUBSTR(id,8) AS INTEGER) DESC LIMIT 1""", (ws,)).fetchone()


def _photo_rule(rule):
    return all(rule.get(k) == PHOTO_RULE[k] for k in ("trigger", "condition", "action"))


def _workflow_submit(conn, ws, f):
    if one(f, "action") != "photo_rule":
        raise ValueError("Unknown workflow action.")
    wf = _latest_workflow(conn, ws)
    if not wf:
        raise ValueError("Approve a repair visit workflow first.")
    owner = one(f, "technician")
    if owner and not any(t["id"] == owner for t in _techs(conn, ws)):
        raise ValueError("Choose a technician in this company.")
    rules = json.loads(wf["confirmation_rules"] or "[]")
    proposed = [r for r in rules if not _photo_rule(r)]
    if owner:
        proposed.append({**PHOTO_RULE, "owner_technician_id": owner})
    if proposed != rules:
        if one(f, "version") != wf["id"]:
            raise ValueError("The workflow has a newer version. Review it before saving.")
        version = int(wf["id"][7:]) + 1
        conn.execute("""INSERT INTO workflows(id,workspace_id,name,steps,confirmation_rules)
            VALUES(?,?,?,?,?)""", (f"VISIT-v{version}", ws, wf["name"], wf["steps"], json.dumps(proposed)))
    return path(ws, "workflows")


def _workflows(conn, ws):
    rows = conn.execute("SELECT * FROM workflows WHERE workspace_id=? ORDER BY name,id", (ws,)).fetchall()
    if not rows:
        return _box("Company workflows", _empty("Approve the company workflow in Founder setup to start.") + _link(ws, "founder", "Open founder setup"))
    current = _latest_workflow(conn, ws)
    techs = _techs(conn, ws)
    entries = []
    if current:
        rules = json.loads(current["confirmation_rules"] or "[]")
        assigned = next((r.get("owner_technician_id") for r in rules if _photo_rule(r)), "")
        options = _options([("", "Rule off"), *((t["id"], t["name"]) for t in techs)], assigned)
        rule = _empty("When the selected appliance has an unknown model, assign someone to obtain its model-label photo at order confirmation.")
        controls = _field("Photo follow-up owner", f'<select name="technician">{options}</select>') + _button("Save rule")
        entries.append(_box("Order confirmation rule", rule + _form(ws, "workflows", "photo_rule", controls, version=current["id"])))
    for wf in rows:
        active = current and current["id"] == wf["id"]
        steps = "".join(f'<li>{esc(s["action"])} · {esc(s["role"])}</li>' for s in json.loads(wf["steps"]))
        rules = json.loads(wf["confirmation_rules"] or "[]")
        rule_labels = "".join(f'<p>{esc(r.get("task", ""))} · {esc(next((t["name"] for t in techs if t["id"] == r.get("owner_technician_id")), "Unassigned"))}</p>' for r in rules)
        entries.append(_box(wf["name"], _empty(wf["id"] + (" · Active for new visits" if active else "")) + f'<ol>{steps}</ol>{rule_labels}'))
    return '<div class="cols">' + ''.join(entries) + '</div>'


def show(conn, ws, page, q):
    if page == "intake":
        return "Repair intake agent", _intake(conn, ws, q)
    if page == "calendar":
        return "Dispatch calendar", _calendar(conn, ws, q)
    if page == "follow-ups":
        return "Follow-ups", _follow_ups(conn, ws, q)
    if page == "workflows":
        return "Company workflows", _workflows(conn, ws)
    raise ValueError("Page not found.")


def submit(conn, ws, page, fields):
    # Extraction may use a remote model. Concurrent prepares converge on the draft's
    # composite primary key without holding a database write lock during inference.
    if page == "intake" and one(fields, "action") == "prepare":
        return _prepare(conn, ws, fields)
    # Serialize the idempotency check and writes, including overlapping dispatches.
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
    if page == "intake":
        return _intake_submit(conn, ws, fields)
    if page == "calendar":
        return _calendar_submit(conn, ws, fields)
    if page == "follow-ups":
        return _follow_submit(conn, ws, fields)
    if page == "workflows":
        return _workflow_submit(conn, ws, fields)
    raise ValueError("Page not found.")
