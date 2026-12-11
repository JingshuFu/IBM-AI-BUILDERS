"""SQLite database layer for the operations workspace."""

import json
import sqlite3
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

DB_PATH = Path(__file__).parent.parent / "workspace.db"
COMPANY_JSON = Path(__file__).parent.parent / "bob-starter" / "company.json"
INBOX_JSON = Path(__file__).parent.parent / "bob-starter" / "inbox.json"
OPERATIONS_JSON = Path(__file__).parent.parent / "bob-starter" / "operations.json"


def workspace_today(workspace) -> date:
    """Use the sample's fixed date or the current date in the company's timezone."""
    if workspace and workspace["demo_date"]:
        return date.fromisoformat(workspace["demo_date"])
    timezone_name = workspace["timezone"] if workspace else "America/Toronto"
    return datetime.now(ZoneInfo(timezone_name)).date()


def get_conn(db_path=None):
    path = db_path or DB_PATH
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS workspaces (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        timezone TEXT NOT NULL DEFAULT 'America/Toronto',
        demo_date TEXT,
        is_sample INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS founder_setup (
        workspace_id TEXT NOT NULL,
        service TEXT,
        team_stage TEXT,
        request_channels TEXT,
        existing_records TEXT,
        handoff TEXT,
        plan_approved INTEGER NOT NULL DEFAULT 0,
        plan_source TEXT NOT NULL DEFAULT 'guided_template',
        completed_steps TEXT NOT NULL DEFAULT '[]',
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        PRIMARY KEY (workspace_id)
    );

    CREATE TABLE IF NOT EXISTS dashboard_layout (
        workspace_id TEXT NOT NULL,
        item_ids TEXT NOT NULL DEFAULT '[]',
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        PRIMARY KEY (workspace_id)
    );

    CREATE TABLE IF NOT EXISTS customers (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        name TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS sites (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        customer_id TEXT NOT NULL,
        name TEXT NOT NULL,
        service_address TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS appliances (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        site_id TEXT NOT NULL,
        type TEXT NOT NULL,
        location TEXT,
        model TEXT,
        model_source_id TEXT,
        location_source_id TEXT
    );

    CREATE TABLE IF NOT EXISTS site_intake_answers (
        workspace_id TEXT NOT NULL,
        site_id TEXT NOT NULL,
        field_id TEXT NOT NULL,
        label TEXT NOT NULL,
        answer TEXT NOT NULL,
        PRIMARY KEY (workspace_id, site_id, field_id)
    );

    CREATE TABLE IF NOT EXISTS technicians (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        name TEXT NOT NULL,
        role TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS shifts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workspace_id TEXT NOT NULL,
        technician_id TEXT NOT NULL,
        date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS travel_estimates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workspace_id TEXT NOT NULL,
        from_site_id TEXT NOT NULL,
        to_site_id TEXT NOT NULL,
        minutes INTEGER NOT NULL,
        source TEXT
    );

    CREATE TABLE IF NOT EXISTS workflows (
        id TEXT NOT NULL,
        workspace_id TEXT NOT NULL,
        name TEXT NOT NULL,
        steps TEXT NOT NULL DEFAULT '[]',
        confirmation_rules TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        PRIMARY KEY (id, workspace_id)
    );

    CREATE TABLE IF NOT EXISTS work_orders (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        site_id TEXT NOT NULL,
        appliance_id TEXT,
        workflow_id TEXT NOT NULL,
        reported_symptom TEXT,
        service_date TEXT,
        scheduled_start TEXT,
        scheduled_end TEXT,
        technician_id TEXT,
        status TEXT NOT NULL DEFAULT 'draft',
        completed_at TEXT,
        actual_minutes INTEGER,
        materials_used TEXT,
        outcome TEXT,
        field_note_id TEXT,
        source_message_id TEXT,
        earliest_access TEXT,
        ai_draft TEXT,
        review_decision TEXT,
        reviewer_id TEXT,
        reviewed_at TEXT
    );

    CREATE TABLE IF NOT EXISTS follow_ups (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        work_order_id TEXT NOT NULL,
        owner_technician_id TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open',
        task TEXT NOT NULL,
        source_note_id TEXT,
        step_id TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS source_notes (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        work_order_id TEXT,
        site_id TEXT,
        author_technician_id TEXT,
        author_role TEXT,
        text TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS knowledge_entries (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        site_id TEXT,
        workflow_id TEXT,
        source_id TEXT,
        status TEXT NOT NULL DEFAULT 'proposed',
        approved_by_technician_id TEXT,
        text TEXT NOT NULL,
        step TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS property_contexts (
        site_id TEXT NOT NULL,
        workspace_id TEXT NOT NULL,
        built_year_value INTEGER,
        built_year_source TEXT,
        built_year_checked TEXT,
        contractor_value TEXT,
        contractor_source TEXT,
        contractor_checked TEXT,
        community_value TEXT,
        community_source TEXT,
        community_checked TEXT,
        reference_case_ids TEXT NOT NULL DEFAULT '[]',
        PRIMARY KEY (site_id, workspace_id)
    );

    CREATE TABLE IF NOT EXISTS reference_cases (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        source TEXT,
        recorded_on TEXT,
        summary TEXT,
        intake_check TEXT
    );

    CREATE TABLE IF NOT EXISTS products (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        label TEXT NOT NULL,
        kind TEXT,
        unit TEXT,
        reorder_at INTEGER,
        target_quantity INTEGER
    );

    CREATE TABLE IF NOT EXISTS stock_movements (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        product_id TEXT NOT NULL,
        date TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        work_order_id TEXT,
        source TEXT
    );

    CREATE TABLE IF NOT EXISTS supplier_offers (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        product_id TEXT NOT NULL,
        supplier TEXT,
        observed_on TEXT,
        unit_price_cents INTEGER,
        regular_price_cents INTEGER,
        basis TEXT,
        source TEXT
    );

    CREATE TABLE IF NOT EXISTS restock_drafts (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        product_id TEXT NOT NULL,
        offer_id TEXT,
        quantity INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        status TEXT NOT NULL DEFAULT 'draft'
    );

    CREATE TABLE IF NOT EXISTS receipts (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        work_order_id TEXT,
        date TEXT NOT NULL,
        amount_cents INTEGER NOT NULL,
        source TEXT
    );

    CREATE TABLE IF NOT EXISTS trips (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        technician_id TEXT,
        work_order_id TEXT,
        date TEXT NOT NULL,
        odometer_start_km INTEGER,
        odometer_end_km INTEGER,
        source TEXT
    );

    CREATE TABLE IF NOT EXISTS agents (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        name TEXT NOT NULL,
        provider TEXT,
        scope TEXT,
        connected INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS subscription_concepts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workspace_id TEXT NOT NULL,
        cadence TEXT,
        status TEXT,
        description TEXT
    );

    CREATE TABLE IF NOT EXISTS import_sources (
        id TEXT PRIMARY KEY,
        workspace_id TEXT NOT NULL,
        source_type TEXT NOT NULL,
        raw_content TEXT,
        import_result TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    -- Business configuration: stores the approved, founder-customised
    -- industry template for a workspace.  One row per workspace.
    -- config_json holds a serialised IndustryTemplate dict.
    -- approved=1 means the founder has accepted this configuration.
    -- plan_source distinguishes 'guided_template' from 'live_model'.
    CREATE TABLE IF NOT EXISTS business_config (
        workspace_id TEXT PRIMARY KEY,
        industry_id  TEXT NOT NULL DEFAULT 'appliance_repair',
        config_json  TEXT NOT NULL DEFAULT '{}',
        approved     INTEGER NOT NULL DEFAULT 0,
        plan_source  TEXT NOT NULL DEFAULT 'guided_template',
        created_at   TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """)
    conn.commit()


def seed_sample_company(conn):
    """Seed sample company data using stable IDs. INSERT OR IGNORE per row — safe to call repeatedly."""
    ws = "COMP-01"

    with open(COMPANY_JSON, encoding="utf-8") as f:
        c = json.load(f)
    with open(OPERATIONS_JSON, encoding="utf-8") as f:
        o = json.load(f)

    company = c["company"]

    # Workspace
    conn.execute(
        "INSERT OR IGNORE INTO workspaces(id,name,timezone,demo_date,is_sample) VALUES(?,?,?,?,1)",
        (ws, company["name"], company["timezone"], company["demo_date"])
    )

    # Founder setup answers
    fa = company["founder_setup_answers"]
    conn.execute(
        """INSERT OR IGNORE INTO founder_setup
        (workspace_id,service,team_stage,request_channels,existing_records,handoff,plan_approved,plan_source,completed_steps)
        VALUES(?,?,?,?,?,?,1,'guided_template','[]')""",
        (ws, fa["service"], fa["team_stage"],
         json.dumps(fa["request_channels"]), fa["existing_records"], fa["handoff"])
    )

    # Include receipts in the starter desk, preserving manually saved layouts.
    previous_defaults = ["metric_today_visits", "metric_unassigned", "metric_completed",
                         "team_follow_ups", "technician_calendar", "agent_intake", "agent_regional"]
    default_items = [*previous_defaults, "daily_figures"]
    conn.execute(
        "INSERT OR IGNORE INTO dashboard_layout(workspace_id,item_ids) VALUES(?,?)",
        (ws, json.dumps(default_items))
    )
    conn.execute(
        """UPDATE dashboard_layout SET item_ids=? WHERE workspace_id=? AND item_ids=?
           AND updated_at=(SELECT created_at FROM workspaces WHERE id=?)""",
        (json.dumps(default_items), ws, json.dumps(previous_defaults), ws),
    )

    # Customers
    for cust in c["customers"]:
        conn.execute("INSERT OR IGNORE INTO customers(id,workspace_id,name) VALUES(?,?,?)",
                     (cust["id"], ws, cust["name"]))

    # Sites
    for site in c["sites"]:
        conn.execute("INSERT OR IGNORE INTO sites(id,workspace_id,customer_id,name,service_address) VALUES(?,?,?,?,?)",
                     (site["id"], ws, site["customer_id"], site["name"], site["service_address"]))

    # Appliances
    for ap in c["appliances"]:
        conn.execute("""INSERT OR IGNORE INTO appliances
            (id,workspace_id,site_id,type,location,model,model_source_id,location_source_id)
            VALUES(?,?,?,?,?,?,?,?)""",
            (ap["id"], ws, ap["site_id"], ap["type"], ap.get("location"),
             ap.get("model"), ap.get("model_source_id"), ap.get("location_source_id")))

    # Technicians
    for tech in c["technicians"]:
        conn.execute("INSERT OR IGNORE INTO technicians(id,workspace_id,name,role) VALUES(?,?,?,?)",
                     (tech["id"], ws, tech["name"], tech["role"]))

    # Shifts
    for sh in c["shifts"]:
        exists = conn.execute(
            "SELECT id FROM shifts WHERE workspace_id=? AND technician_id=? AND date=?",
            (ws, sh["technician_id"], sh["date"])
        ).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO shifts(workspace_id,technician_id,date,start_time,end_time) VALUES(?,?,?,?,?)",
                (ws, sh["technician_id"], sh["date"], sh["start"], sh["end"])
            )

    # Travel estimates
    for te in c["travel_estimates"]:
        exists = conn.execute(
            "SELECT id FROM travel_estimates WHERE workspace_id=? AND from_site_id=? AND to_site_id=?",
            (ws, te["from_site_id"], te["to_site_id"])
        ).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO travel_estimates(workspace_id,from_site_id,to_site_id,minutes,source) VALUES(?,?,?,?,?)",
                (ws, te["from_site_id"], te["to_site_id"], te["minutes"], te["source"])
            )

    # Workflows
    for wf in c["workflows"]:
        conn.execute(
            """INSERT OR IGNORE INTO workflows(id,workspace_id,name,steps,confirmation_rules)
            VALUES(?,?,?,?,?)""",
            (wf["id"], ws, wf["name"],
             json.dumps(wf.get("steps", [])),
             json.dumps(wf.get("confirmation_rules", [])))
        )

    # Work orders
    for wo in c["work_orders"]:
        conn.execute("""INSERT OR IGNORE INTO work_orders
            (id,workspace_id,site_id,appliance_id,workflow_id,reported_symptom,service_date,
            scheduled_start,scheduled_end,technician_id,status,completed_at,
            actual_minutes,materials_used,outcome,field_note_id)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (wo["id"], ws, wo["site_id"], wo.get("appliance_id"), wo["workflow_id"],
             wo.get("reported_symptom"), wo.get("service_date"),
             wo.get("scheduled_start"), wo.get("scheduled_end"),
             wo.get("technician_id"), wo["status"], wo.get("completed_at"),
             wo.get("actual_minutes"), json.dumps(wo.get("materials_used")) if wo.get("materials_used") else None,
             wo.get("outcome"), wo.get("field_note_id")))

    # Follow-ups
    for fu in c["follow_ups"]:
        conn.execute("""INSERT OR IGNORE INTO follow_ups
            (id,workspace_id,work_order_id,owner_technician_id,status,task,source_note_id)
            VALUES(?,?,?,?,?,?,?)""",
            (fu["id"], ws, fu["work_order_id"], fu["owner_technician_id"],
             fu["status"], fu["task"], fu.get("source_note_id")))

    # Source notes
    for note in c["source_notes"]:
        conn.execute("""INSERT OR IGNORE INTO source_notes
            (id,workspace_id,work_order_id,site_id,author_technician_id,author_role,text)
            VALUES(?,?,?,?,?,?,?)""",
            (note["id"], ws, note.get("work_order_id"), note.get("site_id"),
             note.get("author_technician_id"), note.get("author_role"), note["text"]))

    # Knowledge entries
    for ke in c["knowledge_entries"]:
        conn.execute("""INSERT OR IGNORE INTO knowledge_entries
            (id,workspace_id,site_id,workflow_id,source_id,status,approved_by_technician_id,text)
            VALUES(?,?,?,?,?,?,?,?)""",
            (ke["id"], ws, ke.get("site_id"), ke.get("workflow_id"),
             ke.get("source_id"), ke.get("status", "proposed"),
             ke.get("approved_by_technician_id"), ke["text"]))

    # Operations data
    for pc in o["property_contexts"]:
        by = pc.get("built_year") or {}
        cont = pc.get("contractor") or {}
        comm = pc.get("community") or {}
        conn.execute("""INSERT OR IGNORE INTO property_contexts
            (site_id,workspace_id,built_year_value,built_year_source,built_year_checked,
            contractor_value,contractor_source,contractor_checked,
            community_value,community_source,community_checked,reference_case_ids)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (pc["site_id"], ws,
             by.get("value"), by.get("source"), by.get("checked_on"),
             cont.get("value"), cont.get("source"), cont.get("checked_on"),
             comm.get("value"), comm.get("source"), comm.get("checked_on"),
             json.dumps(pc.get("reference_case_ids", []))))

    for rc in o["reference_cases"]:
        conn.execute("""INSERT OR IGNORE INTO reference_cases
            (id,workspace_id,source,recorded_on,summary,intake_check)
            VALUES(?,?,?,?,?,?)""",
            (rc["id"], ws, rc.get("source"), rc.get("recorded_on"),
             rc.get("summary"), rc.get("intake_check")))

    for prod in o["products"]:
        conn.execute("""INSERT OR IGNORE INTO products
            (id,workspace_id,label,kind,unit,reorder_at,target_quantity)
            VALUES(?,?,?,?,?,?,?)""",
            (prod["id"], ws, prod["label"], prod.get("kind"),
             prod.get("unit"), prod.get("reorder_at"), prod.get("target_quantity")))

    for mov in o["stock_movements"]:
        conn.execute("""INSERT OR IGNORE INTO stock_movements
            (id,workspace_id,product_id,date,quantity,work_order_id,source)
            VALUES(?,?,?,?,?,?,?)""",
            (mov["id"], ws, mov["product_id"], mov["date"], mov["quantity"],
             mov.get("work_order_id"), mov.get("source")))

    for offer in o["supplier_offers"]:
        conn.execute("""INSERT OR IGNORE INTO supplier_offers
            (id,workspace_id,product_id,supplier,observed_on,unit_price_cents,regular_price_cents,basis,source)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            (offer["id"], ws, offer["product_id"], offer.get("supplier"),
             offer.get("observed_on"), offer.get("unit_price_cents"),
             offer.get("regular_price_cents"), offer.get("basis"), offer.get("source")))

    for receipt in o["receipts"]:
        conn.execute("""INSERT OR IGNORE INTO receipts
            (id,workspace_id,work_order_id,date,amount_cents,source)
            VALUES(?,?,?,?,?,?)""",
            (receipt["id"], ws, receipt.get("work_order_id"),
             receipt["date"], receipt["amount_cents"], receipt.get("source")))

    for trip in o["trips"]:
        conn.execute("""INSERT OR IGNORE INTO trips
            (id,workspace_id,technician_id,work_order_id,date,odometer_start_km,odometer_end_km,source)
            VALUES(?,?,?,?,?,?,?,?)""",
            (trip["id"], ws, trip.get("technician_id"), trip.get("work_order_id"),
             trip["date"], trip.get("odometer_start_km"), trip.get("odometer_end_km"),
             trip.get("source")))

    for agent in o["agents"]:
        conn.execute("""INSERT OR IGNORE INTO agents
            (id,workspace_id,name,provider,scope,connected)
            VALUES(?,?,?,?,?,0)""",
            (agent["id"], ws, agent["name"], agent.get("provider"), agent.get("scope")))

    sub = o.get("subscription_concept", {})
    exists_sub = conn.execute(
        "SELECT id FROM subscription_concepts WHERE workspace_id=?", (ws,)
    ).fetchone()
    if not exists_sub:
        conn.execute("""INSERT INTO subscription_concepts(workspace_id,cadence,status,description)
            VALUES(?,?,?,?)""",
            (ws, sub.get("cadence"), sub.get("status"), sub.get("description")))

    # Business config — seed appliance_repair for the sample company
    from industry_config import APPLIANCE_REPAIR, template_to_db_dict  # local import avoids circular
    config_json = json.dumps(template_to_db_dict(APPLIANCE_REPAIR))
    conn.execute(
        """INSERT OR IGNORE INTO business_config
        (workspace_id, industry_id, config_json, approved, plan_source)
        VALUES (?, 'appliance_repair', ?, 1, 'guided_template')""",
        (ws, config_json),
    )

    conn.commit()


def get_or_init(db_path=None):
    conn = get_conn(db_path)
    init_db(conn)
    seed_sample_company(conn)
    return conn
