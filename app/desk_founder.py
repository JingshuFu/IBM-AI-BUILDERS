"""Founder guidance, customer records and equipment evidence for the web workspace."""

import hashlib
import json
import math
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from db import workspace_today
from desk_ui import esc, one, path
from founder_domain import (
    apply_llm_overrides, build_setup_plan, call_llm_for_industry_config,
    load_business_config, save_business_config,
)
from industry_config import (
    INDUSTRY_DISPLAY_NAMES, detect_industry, get_template, template_from_db_dict,
    template_to_db_dict,
)

STARTER = Path(__file__).resolve().parents[1] / "bob-starter"
if str(STARTER) not in sys.path:
    sys.path.insert(0, str(STARTER))

from regional_equipment_agent import FIXTURE, lookup, run_agent

PAGES = {"founder", "customers", "equipment"}
CHANNELS = ("Phone", "SMS", "Email", "Walk-in")
TEAMS = ("Solo founder", "Owner with a first hire")


def _id(prefix):
    return f"{prefix}-{uuid.uuid4().hex}"


def _options(items, selected=""):
    return "".join(
        f'<option value="{esc(value)}"{" selected" if value == selected else ""}>{esc(label)}</option>'
        for value, label in items
    )


def _field(label, key, value="", *, required=False, area=False):
    attr = " required" if required else ""
    key = esc(key)
    value = esc(value or "")
    control = (f'<textarea name="{key}" rows="2"{attr}>{value}</textarea>' if area else
               f'<input name="{key}" value="{value}"{attr}>')
    return f'<label class="field"><span>{esc(label)}</span>{control}</label>'


def _select(label, key, choices, selected=""):
    return (f'<label class="field"><span>{esc(label)}</span><select name="{esc(key)}">'
            f'{_options(choices, selected)}</select></label>')


def _check(key, value, label, checked=False):
    return (f'<label><input type="checkbox" name="{esc(key)}" value="{esc(value)}"'
            f'{" checked" if checked else ""}> <span>{esc(label)}</span></label>')


def _form(ws, page, action, body, button):
    return (f'<form class="stack" action="{esc(path(ws, page))}" method="post">'
            f'<input type="hidden" name="action" value="{action}">{body}'
            f'<div><button class="action" type="submit">{esc(button)}</button></div></form>')


def _sources(value):
    """Read both old single-channel answers and lists written by either UI."""
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except (ValueError, TypeError):
        parsed = value
    if isinstance(parsed, str):
        parsed = [part.strip() for part in parsed.split(",")]
    if not isinstance(parsed, list):
        return []
    known = {channel.casefold(): channel for channel in CHANNELS}
    return list(dict.fromkeys(known.get(v.casefold().strip(), v.strip())
                              for v in parsed if isinstance(v, str) and v.strip()))


def _state(conn, ws):
    company = conn.execute("SELECT * FROM workspaces WHERE id=?", (ws,)).fetchone()
    if not company:
        raise ValueError("Workspace not found.")
    row = conn.execute("SELECT * FROM founder_setup WHERE workspace_id=?", (ws,)).fetchone()
    setup = dict(row) if row else {}
    template = load_business_config(conn, ws)
    if not template or not template.display_name:
        template = get_template(detect_industry(setup.get("service") or ""))
    return company, setup, template


def _plan_revision(template):
    encoded = json.dumps(template_to_db_dict(template), sort_keys=True).encode()
    return hashlib.sha256(encoded).hexdigest()


def _founder(conn, ws, q):
    company, setup, template = _state(conn, ws)
    channels = _sources(setup.get("request_channels"))
    checkboxes = "".join(_check("channels", ch, ch, ch in channels)
                         for ch in dict.fromkeys([*CHANNELS, *channels]))
    teams = list(dict.fromkeys([*TEAMS, setup.get("team_stage") or TEAMS[0]]))
    profile = _field("Company name", "name", company["name"], required=True)
    profile += _field("What service do you offer?", "service", setup.get("service"), required=True, area=True)
    profile += _select("Team", "team", [(x, x) for x in teams], setup.get("team_stage") or TEAMS[0])
    choices = [("", "Suggest from my service description"), *INDUSTRY_DISPLAY_NAMES.items()]
    profile += _select("Industry template", "industry", choices)
    profile += (f'<fieldset class="request-channels"><legend>Where do new requests come from? '
                f'<span>Select all that apply.</span></legend>'
                f'<div class="channel-options">{checkboxes}</div></fieldset>')
    profile += _field("What do you already record?", "existing_records", setup.get("existing_records"))
    profile += _field("How does your team hand off work?", "handoff", setup.get("handoff"), area=True)
    if os.getenv("SETUP_MODEL_URL") and os.getenv("SETUP_MODEL_NAME"):
        profile += _check("model", "yes", "Ask the configured model to suggest a new plan")
    left = '<section class="box"><h2>Company profile</h2>'
    left += _form(ws, "founder", "profile", profile, "Save company profile") + '</section>'
    if not setup.get("service"):
        right = ('<section class="box"><h2>Your setup plan</h2><p class="context">'
                 'Describe your service to get a suggested intake form, workflow and onboarding steps.</p></section>')
        return "Founder guide", f'<div class="cols">{left}{right}</div>'

    approved = bool(setup["plan_approved"])
    source = "Model-assisted" if setup.get("plan_source") == "live_model" else "Guided template"
    right = (f'<section class="box"><h2>{esc(template.display_name)} setup plan</h2>'
             f'<p class="context">{source} · {"Approved" if approved else "Draft for your review"}</p>'
             f'<p>{esc(template.setup_plan_notes)}</p><ol>')
    for step in build_setup_plan(template, setup.get("team_stage") != TEAMS[0]):
        right += f'<li><strong>{esc(step["action"])}</strong></li>'
    right += f'</ol><a class="outline" href="{esc(path(ws,"customers"))}">Open customer records</a>'
    if approved:
        right += f' <a class="action" href="{esc(path(ws))}">Open owner dashboard</a>'
    right += '</section>'
    config = (f'<input type="hidden" name="revision" value="{_plan_revision(template)}">'
              '<fieldset><legend>Fields to collect</legend><div class="channel-options">')
    config += "".join(_check("field", item.id, item.label, True) for item in template.intake_fields)
    config += '</div></fieldset>' + _field("Add a field (optional)", "new_field")
    config += ('<fieldset><legend>Workflow steps in order</legend>'
               '<p class="context">Edit actions and owners. Clear an action to remove that step.</p>')
    for step in template.workflow_steps:
        config += ('<div class="cols">' + _field("Action", "step_action", step.action)
                   + _field("Owner role", "step_role", step.role) + '</div>')
    config += ('</fieldset><div class="cols">' + _field("Add a step (optional)", "new_action")
               + _field("Owner for the new step", "new_role") + '</div>')
    edit = ('<section class="box"><h2>Intake fields and company workflow</h2>'
            + _form(ws, "founder", "approve", config, "Approve and save workflow") + '</section>')
    agents = ''.join(f'<div class="entry"><strong>{esc(a.name)}</strong><p>{esc(a.reason)}</p></div>'
                     for a in template.agents if a.relevance != "not_applicable")
    return "Founder guide", (f'<div class="stack"><div class="cols">{left}{right}</div>{edit}'
                             f'<section class="box"><h2>Suggested agents</h2>{agents}</section></div>')


def _save_profile(conn, ws, f):
    _, setup, current = _state(conn, ws)
    name, service = one(f, "name").strip(), one(f, "service").strip()
    if not name or not service:
        raise ValueError("Enter a company name and service description.")
    team = one(f, "team", TEAMS[0])
    if team not in {*TEAMS, setup.get("team_stage")}:
        raise ValueError("Select a team stage from this company profile.")
    industry = one(f, "industry")
    if industry and industry not in INDUSTRY_DISPLAY_NAMES:
        raise ValueError("Choose a listed industry.")
    unchanged_service = service == setup.get("service")
    industry = industry or (current.industry_id if unchanged_service else detect_industry(service))
    same_plan = current.industry_id == industry and bool(setup.get("service"))
    template = current if same_plan else get_template(industry)
    source = (setup.get("plan_source") or "guided_template") if same_plan else "guided_template"
    wanted = set(f.get("channels", []))
    choices = dict.fromkeys([*CHANNELS, *_sources(setup.get("request_channels"))])
    if not wanted.issubset(choices):
        raise ValueError("Choose the sources listed in your company profile.")
    channels = [ch for ch in choices if ch in wanted]
    notice = "saved"
    if one(f, "model") == "yes":
        url, model = os.getenv("SETUP_MODEL_URL"), os.getenv("SETUP_MODEL_NAME")
        response = call_llm_for_industry_config(service, url, model) if url and model else None
        notice = "model-fallback"
        if isinstance(response, dict) and response.get("industry_id", industry) in INDUSTRY_DISPLAY_NAMES:
            try:
                suggested = apply_llm_overrides(get_template(response.get("industry_id", industry)), response)
                if suggested.workflow_steps and suggested.intake_fields:
                    template, source, same_plan, notice = suggested, "live_model", False, "saved"
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
    approved = bool(same_plan and setup.get("plan_approved"))
    conn.execute("UPDATE workspaces SET name=? WHERE id=?", (name, ws))
    conn.execute("""INSERT INTO founder_setup
        (workspace_id, service, team_stage, request_channels, existing_records, handoff,
         plan_approved, plan_source, completed_steps)
        VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(workspace_id) DO UPDATE SET
        service=excluded.service, team_stage=excluded.team_stage, request_channels=excluded.request_channels,
        existing_records=excluded.existing_records, handoff=excluded.handoff, plan_approved=excluded.plan_approved,
        plan_source=excluded.plan_source, completed_steps=excluded.completed_steps, updated_at=datetime('now')""",
        (ws, service, team, json.dumps(channels), one(f, "existing_records").strip(), one(f, "handoff").strip(),
         int(approved), source, (setup.get("completed_steps") or "[]") if same_plan else "[]"))
    save_business_config(conn, ws, template, approved=approved, plan_source=source, commit=False)
    return path(ws, "founder", notice=notice)


def _approve(conn, ws, f):
    _, setup, template = _state(conn, ws)
    if not setup.get("service"):
        raise ValueError("Save the company profile first.")
    if "revision" in f and one(f, "revision") != _plan_revision(template):
        raise ValueError("The setup plan has changed. Review the current fields and workflow before approving.")
    data = template_to_db_dict(template)
    selected = set(f.get("field", []))
    data["intake_fields"] = [field for field in data["intake_fields"] if field["id"] in selected]
    new_field = one(f, "new_field").strip()
    if new_field:
        data["intake_fields"].append(dict(id=_id("custom"), label=new_field, kind="text", required=False))
    if not data["intake_fields"]:
        raise ValueError("Keep at least one intake field.")
    actions, roles = f.get("step_action", []), f.get("step_role", [])
    if len(actions) != len(template.workflow_steps) or len(roles) != len(actions):
        raise ValueError("The plan changed. Reload it before saving.")
    steps = []
    for original, action, role in zip(data["workflow_steps"], actions, roles):
        if action.strip():
            if not role.strip():
                raise ValueError("Give each workflow action an owner role.")
            steps.append({**original, "action": action.strip(), "role": role.strip()})
    if one(f, "new_action").strip():
        if not one(f, "new_role").strip():
            raise ValueError("Give the new workflow step an owner role.")
        steps.append(dict(id=_id("step"), action=one(f, "new_action").strip(), role=one(f, "new_role").strip(), detail=""))
    if not steps:
        raise ValueError("Keep at least one workflow action.")
    data["workflow_steps"] = steps
    latest = conn.execute("""SELECT id, steps, confirmation_rules FROM workflows
        WHERE workspace_id=? AND id GLOB 'VISIT-v[0-9]*'
        ORDER BY CAST(SUBSTR(id,8) AS INTEGER) DESC LIMIT 1""", (ws,)).fetchone()
    if not latest or steps != json.loads(latest["steps"]):
        version = 1 if not latest else int(latest["id"][7:]) + 1
        conn.execute("""INSERT INTO workflows(id,workspace_id,name,steps,confirmation_rules)
            VALUES(?,?,?,?,?)""", (f"VISIT-v{version}", ws, f"{template.display_name} workflow",
                                   json.dumps(steps), latest["confirmation_rules"] if latest else "[]"))
    save_business_config(conn, ws, template_from_db_dict(data), approved=True,
                         plan_source=setup["plan_source"], commit=False)
    pins = ["metric_today_visits", "metric_unassigned", "metric_completed",
            "daily_figures", "technician_calendar", "team_follow_ups"]
    pins.extend(agent.id for agent in template.agents if agent.relevance == "core")
    conn.execute("INSERT OR IGNORE INTO dashboard_layout(workspace_id,item_ids) VALUES(?,?)",
                 (ws, json.dumps(list(dict.fromkeys(pins)))))
    done = json.loads(setup["completed_steps"] or "[]")
    done = list(dict.fromkeys([*done, "step_describe", "step_records", "step_workflow"]))
    conn.execute("""UPDATE founder_setup SET plan_approved=1, completed_steps=?,
        updated_at=datetime('now') WHERE workspace_id=?""", (json.dumps(done), ws))
    return path(ws, "founder", notice="approved")


def _asset_fields():
    return (_field("Equipment type", "type") + _field("Equipment location", "location")
            + _field("Model number (if known)", "model")
            + _select("Model evidence", "evidence", [
                ("reported", "Reported by customer"), ("label", "Read from this unit’s label"),
                ("record", "Documented service record"),
            ]) + _field("Source or reference", "reference"))


def _extra_fields(template):
    standard = {"client_name", "customer_name", "service_address", "appliance_type",
                "appliance_location", "model_number", "reported_symptom", "cleaning_scope", "services_requested"}
    return [f for f in template.intake_fields if f.id not in standard]


def _extra_input(item):
    key = "detail_" + item.id
    if item.kind == "select" and item.options:
        return _select(item.label, key, [("", "Select if known"), *((v, v) for v in item.options)])
    if item.kind == "checkbox":
        return _select(item.label, key, [("", "Unrecorded"), ("Yes", "Yes"), ("No", "No")])
    if item.kind == "number":
        return f'<label class="field"><span>{esc(item.label)}</span><input type="number" step="any" name="{esc(key)}"></label>'
    return _field(item.label, key, area=item.kind == "textarea")


def _customers(conn, ws, q):
    _, _, template = _state(conn, ws)
    customers = conn.execute("SELECT id, name FROM customers WHERE workspace_id=? ORDER BY name", (ws,)).fetchall()
    sites = conn.execute("""SELECT s.*, c.name AS customer, p.community_value AS area FROM sites s
        JOIN customers c ON c.workspace_id=s.workspace_id AND c.id=s.customer_id
        LEFT JOIN property_contexts p ON p.workspace_id=s.workspace_id AND p.site_id=s.id
        WHERE s.workspace_id=? ORDER BY c.name, s.name, s.id""", (ws,)).fetchall()
    assets = conn.execute("""SELECT * FROM appliances WHERE workspace_id=? ORDER BY type, location, id""",
                          (ws,)).fetchall()
    by_site = {}
    for a in assets:
        by_site.setdefault(a["site_id"], []).append(a)
    details = {}
    for answer in conn.execute("SELECT * FROM site_intake_answers WHERE workspace_id=? ORDER BY label", (ws,)):
        details.setdefault(answer["site_id"], []).append(
            f'<li>{esc(answer["label"])} · {esc(answer["answer"])}</li>')
    by_customer = {}
    for site in sites:
        units = ''.join(f'<li>{esc(a["type"])} · {esc(a["location"] or "Location unknown")} · '
                        f'{esc(a["model"] or "Model unknown")}</li>' for a in by_site.get(site["id"], []))
        by_customer.setdefault(site["customer_id"], []).append(
            f'<div><strong>{esc(site["name"])}</strong> · {esc(site["service_address"])}'
            f'{(" · " + esc(site["area"])) if site["area"] else ""}<ul>{units}'
            f'{"".join(details.get(site["id"], []))}</ul></div>')
    directory = ''.join(f'<article class="entry"><h3>{esc(c["name"])}</h3>'
                        + ''.join(by_customer.get(c["id"], [])) + '</article>' for c in customers)
    if not directory:
        directory = '<p class="context">Add your first customer and service address below.</p>'
    client = template.client_label.capitalize()
    site_label = template.site_label.capitalize()
    form = _select(f"{client} for this site", "customer_id", [
        ("", f"New {template.client_label}"), *((c["id"], c["name"]) for c in customers)])
    form += _field(f"New {template.client_label} name", "name")
    form += _field(f"{site_label} name", "site_name") + _field("Service address", "address", required=True)
    form += _field("Service area or community", "region")
    form += _field(f"{(template.symptom_label or 'Service notes').capitalize()} (optional)", "notes", area=True)
    if template.industry_id == "appliance_repair":
        form += '<details><summary>Record equipment at this site</summary><div class="stack">' + _asset_fields() + '</div></details>'
    extra = "".join(_extra_input(item) for item in _extra_fields(template))
    if extra:
        form += f'<details><summary>Additional intake details</summary><div class="stack">{extra}</div></details>'
    sections = '<section class="box"><h2>Add a service site</h2>'
    sections += _form(ws, "customers", "site", form, "Save customer and site") + '</section>'
    if sites:
        options = [(s["id"], f'{s["customer"]} · {s["name"]} · {s["service_address"]}') for s in sites]
        form = _select("Service site", "site_id", options) + _asset_fields()
        sections += '<section class="box"><h2>Add equipment to a saved site</h2>'
        sections += _form(ws, "customers", "asset", form, "Save equipment") + '</section>'
    return "Customers and equipment", (f'<div class="stack"><section class="box"><h2>{esc(client)} directory</h2>'
                                       f'{directory}</section><div class="cols">{sections}</div></div>')


def _asset(conn, ws, site, f):
    kind = one(f, "type").strip()
    model, location = one(f, "model").strip(), one(f, "location").strip()
    if not kind:
        raise ValueError("Enter an equipment type.")
    source_id = None
    if model:
        evidence = one(f, "evidence", "reported")
        methods = {"label": "Model label", "record": "Service record", "reported": "Customer report"}
        if evidence not in methods:
            raise ValueError("Choose the source of the model number.")
        source_id = _id("NOTE")
        reference = one(f, "reference").strip()
        text = f"{methods[evidence]}: {kind}, {model}." + (f" {reference}" if reference else "")
        conn.execute("INSERT INTO source_notes(id,workspace_id,site_id,author_role,text) VALUES(?,?,?,?,?)",
                     (source_id, ws, site, methods[evidence], text))
    conn.execute("""INSERT INTO appliances(id,workspace_id,site_id,type,location,model,model_source_id)
                 VALUES(?,?,?,?,?,?,?)""", (_id("AP"), ws, site, kind, location, model or None, source_id))


def _save_customer(conn, ws, f):
    company, _, template = _state(conn, ws)
    action = one(f, "action")
    if action == "asset":
        site = one(f, "site_id")
        if not conn.execute("SELECT 1 FROM sites WHERE workspace_id=? AND id=?", (ws, site)).fetchone():
            raise ValueError("Select a service site in this workspace.")
        _asset(conn, ws, site, f)
    elif action == "site":
        address = one(f, "address").strip()
        if not address:
            raise ValueError("Enter the service address.")
        customer = one(f, "customer_id")
        if customer:
            row = conn.execute("SELECT name FROM customers WHERE workspace_id=? AND id=?", (ws, customer)).fetchone()
            if not row:
                raise ValueError("Choose a customer in this workspace.")
            name = row["name"]
        else:
            name = one(f, "name").strip()
            if not name:
                raise ValueError("Enter a new customer name or choose an existing customer.")
            customer = _id("C")
            conn.execute("INSERT INTO customers(id,workspace_id,name) VALUES(?,?,?)", (customer, ws, name))
        site = _id("S")
        conn.execute("INSERT INTO sites(id,workspace_id,customer_id,name,service_address) VALUES(?,?,?,?,?)",
                     (site, ws, customer, one(f, "site_name").strip() or name, address))
        region, notes = one(f, "region").strip(), one(f, "notes").strip()
        if region:
            conn.execute("""INSERT INTO property_contexts(site_id,workspace_id,community_value,
                         community_source,community_checked) VALUES(?,?,?,?,?)""",
                         (site, ws, region, "Company intake", workspace_today(company).isoformat()))
        if notes:
            conn.execute("INSERT INTO source_notes(id,workspace_id,site_id,author_role,text) VALUES(?,?,?,?,?)",
                         (_id("NOTE"), ws, site, "Founder setup", notes))
        for item in _extra_fields(template):
            answer = one(f, "detail_" + item.id).strip()
            if answer:
                if item.kind == "select" and item.options and answer not in item.options:
                    raise ValueError(f"Choose a listed answer for {item.label}.")
                if item.kind == "checkbox" and answer not in {"Yes", "No"}:
                    raise ValueError(f"Choose Yes or No for {item.label}.")
                if item.kind == "number":
                    try:
                        finite = math.isfinite(float(answer))
                    except ValueError:
                        finite = False
                    if not finite:
                        raise ValueError(f"Enter a number for {item.label}.")
                conn.execute("INSERT INTO site_intake_answers(workspace_id,site_id,field_id,label,answer) VALUES(?,?,?,?,?)",
                             (ws, site, item.id, item.label, answer))
        if any(one(f, key).strip() for key in ("type", "location", "model", "reference")):
            _asset(conn, ws, site, f)
    else:
        raise ValueError("Unknown customer action.")
    return path(ws, "customers", notice="saved")


def _evidence(conn, ws, company):
    """Shape scoped operational records for the same lookup used by the demo archive."""
    data = dict(company_id=ws, synthetic=bool(company["is_sample"]), areas=[], sites=[], units=[],
                observations=[], as_of=workspace_today(company).isoformat())
    sites = conn.execute("""SELECT s.id, s.name, s.service_address, p.community_value
        FROM sites s LEFT JOIN property_contexts p ON p.workspace_id=s.workspace_id AND p.site_id=s.id
        WHERE s.workspace_id=? ORDER BY s.name""", (ws,)).fetchall()
    areas = {}
    for site in sites:
        region = (site["community_value"] or "").partition(" · ")[0].strip()
        area = "area-" + region.casefold() if region else "no-area"
        areas[area] = region or "Sites without a recorded area"
        data["sites"].append(dict(id=site["id"], name=site["name"], address=site["service_address"], area_id=area))
    data["areas"] = [dict(id=key, name=value) for key, value in areas.items()]
    rows = conn.execute("""SELECT a.*, n.id AS note_id, n.text, n.author_role, n.created_at
        FROM appliances a JOIN sites s ON s.workspace_id=a.workspace_id AND s.id=a.site_id
        LEFT JOIN source_notes n ON n.workspace_id=a.workspace_id AND n.id=a.model_source_id
        WHERE a.workspace_id=? ORDER BY a.type, a.location""", (ws,)).fetchall()
    documented = {}
    if ws == "COMP-01" and company["is_sample"]:
        archive = json.loads(FIXTURE.read_text(encoding="utf-8"))
        documented = {(r["unit_id"], r["source_id"], r["model"]): r for r in archive["observations"]}
    for row in rows:
        data["units"].append(dict(id=row["id"], site_id=row["site_id"], type=row["type"], location=row["location"]))
        if not row["model"]:
            continue
        kind = {"Model label": "model_label", "Service record": "service_record"}.get(row["author_role"],
                                                                                   "occupant_report")
        observed = data["as_of"]
        if row["created_at"] and not company["is_sample"]:
            stamp = datetime.fromisoformat(row["created_at"])
            stamp = stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)
            observed = stamp.astimezone(ZoneInfo(company["timezone"])).date().isoformat()
        old = documented.get((row["id"], row["note_id"], row["model"]))
        if old:
            kind, observed = old["kind"], old["observed_on"]
        data["observations"].append(dict(id="OBS-" + row["id"], unit_id=row["id"], model=row["model"], kind=kind,
                                         source_id=row["note_id"] or row["id"], observed_on=observed,
                                         excerpt=row["text"] or f'Workspace equipment record lists {row["model"]}.'))
    return data


def _equipment(conn, ws, q, *, live=False):
    company, _, _ = _state(conn, ws)
    archive_allowed = ws == "COMP-01" and bool(company["is_sample"])
    collection = one(q, "collection", "archive" if archive_allowed else "workspace")
    archive = collection == "archive" and archive_allowed
    if archive:
        data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    else:
        data = _evidence(conn, ws, company)
    sources = [("workspace", "Company equipment records")]
    if archive_allowed:
        sources.append(("archive", "Synthetic regional evidence archive"))
    form = _select("Evidence collection", "collection", sources, "archive" if archive else "workspace")
    if not data["units"]:
        return "Regional equipment agent", (
            '<section class="box"><h2>Equipment evidence</h2><p class="context">'
            'Add a site, its service area and a physical unit to start this company’s lookup.</p>'
            f'<a class="action" href="{esc(path(ws,"customers"))}">Open customer records</a></section>')
    areas = [(a["id"], a["name"]) for a in data["areas"]]
    area = one(q, "area")
    if area not in dict(areas):
        area = areas[0][0]
    kinds = sorted({u["type"] for u in data["units"]}, key=str.casefold)
    selected_type = one(q, "type", "Washer")
    if selected_type not in kinds:
        selected_type = kinds[0]
    sites = [s for s in data["sites"] if s["area_id"] == area]
    units = {u["id"]: u for u in data["units"] if u["type"] == selected_type}
    matches = {u["site_id"] for u in units.values()}
    targets = [("", "Area overview")]
    for site in sites:
        if site["id"] not in matches:
            continue
        targets.append((site["id"], site["name"]))
        for u in units.values():
            if u["site_id"] == site["id"]:
                targets.append((u["id"], f'{site["name"]} · {u["type"]} · {u["location"] or u["id"]}'))
    target = one(q, "target")
    if target not in dict(targets):
        target = ""
    unit = units.get(target)
    site_id = unit["site_id"] if unit else target or None
    form += _select("Service area", "area", areas, area)
    form += _select("Equipment type", "type", [(k, k) for k in kinds], selected_type)
    form += _select("Target site or unit", "target", targets, target)
    if os.getenv("REGIONAL_MODEL_URL") and os.getenv("REGIONAL_MODEL_NAME"):
        form += _check("live", "yes", "Send selected evidence to the configured model for review")
        form += _field("Question for model review (optional)", "question", one(q, "question"))
    result = run_agent(lookup(data, ws, area, selected_type, site_id, unit["id"] if unit else None),
                       live=live, question=one(q, "question"))
    modes = {"local_evidence": "Local evidence lookup", "local_fallback": "Local evidence fallback",
             "live_model_review": "Model-assisted evidence review"}
    info = _form(ws, "equipment", "lookup", form, "Run lookup")
    source_text = "Synthetic regional archive" if archive else ("Sample company records" if company["is_sample"] else "Company equipment records")
    body = (f'<section class="box"><h2>{esc(dict(areas)[area])} · {esc(selected_type)}</h2>'
            f'<p class="context">{source_text} · {modes[result["execution_mode"]]}</p>'
            f'<p>{result["unit_count"]} physical units · {result["verified_count"]} verified · '
            f'{result["unknown_count"]} unresolved</p>')
    if result.get("provider_notice"):
        body += f'<p role="status">{esc(result["provider_notice"])}</p>'
    for m in result["models"]:
        body += f'<div class="entry"><strong>{esc(m["model"])}</strong> · {m["unit_count"]} verified units</div>'
    if result["target"]:
        target_data = result["target"]
        body += (f'<h3>Selected equipment</h3><p>{esc(target_data["status"].replace("_", " ").capitalize())}'
                 f' · {esc(target_data["model"] or "Model undetermined")}</p>')
    if result["next_action"]:
        body += f'<h3>Next verification question</h3><p>{esc(result["next_action"])}</p>'
    site_names = {s["id"]: s["name"] for s in sites}
    for item in result["area_units"]:
        body += f'<div class="entry"><strong>{esc(site_names[item["site_id"]])} · {esc(item["location"] or item["id"])}</strong>'
        body += f'<p>{esc(item["status"].capitalize())} · {esc(item["model"] or "Model undetermined")}</p>'
        for obs in item["evidence"]:
            body += (f'<p>{esc(obs["excerpt"])} <small>{esc(obs["source_id"])} · '
                     f'{esc(obs["observed_on"])}{" · Selected evidence" if obs["id"] in result.get("highlighted_observation_ids", []) else ""}</small></p>')
        body += '</div>'
    return "Regional equipment agent", (f'<div class="cols"><section class="box"><h2>Equipment lookup</h2>'
                                       f'{info}</section>{body}</section></div>')


def show(conn, ws, page, q):
    title, body = {"founder": _founder, "customers": _customers, "equipment": _equipment}[page](conn, ws, q)
    notices = {"saved": "Changes saved.", "approved": "Company workflow approved and saved.",
               "model-fallback": "Model suggestions were unavailable. Your company profile and available plan were saved."}
    notice = notices.get(one(q, "notice"))
    return title, (f'<p class="context" role="status">{notice}</p>' if notice else "") + body


def submit(conn, ws, page, fields):
    if page == "equipment":
        return _equipment(conn, ws, fields, live=one(fields, "live") == "yes")
    try:
        with conn:
            if page == "customers":
                return _save_customer(conn, ws, fields)
            action = one(fields, "action")
            if page == "founder" and action == "profile":
                return _save_profile(conn, ws, fields)
            if page == "founder" and action == "approve":
                if not conn.in_transaction:
                    conn.execute("BEGIN IMMEDIATE")
                return _approve(conn, ws, fields)
            raise ValueError("Unknown form action.")
    except ValueError as error:
        title, body = show(conn, ws, page, {})
        return title, f'<p class="context" role="alert">{esc(str(error))}</p>{body}'
