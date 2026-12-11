"""SQLite-backed operations pages for the repair workspace."""

import csv
import hashlib
import io
import json
import uuid
from datetime import date

from db import workspace_today
from desk_ui import esc, one, path


PAGES = {"stock", "daily", "knowledge", "agents", "import"}
TITLES = {
    "stock": "Stock & supplier offers",
    "daily": "Daily operating figures",
    "knowledge": "Company knowledge",
    "agents": "Agent catalog",
    "import": "Import records",
}


def _box(heading, body):
    return f'<section class="box"><h3>{esc(heading)}</h3>{body}</section>'


def _entry(heading, detail):
    return f'<div class="entry"><strong>{esc(heading)}</strong><small>{esc(detail)}</small></div>'


def _url(ws, page, **kwargs):
    return esc(path(ws, page, **kwargs))


def _hidden(name, value):
    return f'<input type="hidden" name="{name}" value="{esc(value)}">'


def _options(pairs, selected=""):
    return "".join(
        f'<option value="{esc(value)}"{" selected" if value == selected else ""}>{esc(label)}</option>'
        for value, label in pairs
    )


def _form(ws, page, command, controls, button):
    return (f'<form method="post" action="{_url(ws, page)}">{_hidden("action", command)}'
            f'{controls}<button class="action" type="submit">{esc(button)}</button></form>')


def _money(cents):
    return f"CAD {cents / 100:,.2f}"


def _stock(conn, ws, q):
    products = conn.execute("""
        SELECT p.*, COALESCE(SUM(m.quantity), 0) AS on_hand
        FROM products p LEFT JOIN stock_movements m ON p.id=m.product_id AND p.workspace_id=m.workspace_id
        WHERE p.workspace_id=? GROUP BY p.id ORDER BY p.label
    """, (ws,)).fetchall()
    if not products:
        return _box("Inventory", "<p>No stock items have been recorded in this workspace.</p>")
    chosen = one(q, "product", products[0]["id"])
    prod = next((p for p in products if p["id"] == chosen), None)
    if prod is None:
        raise ValueError("Choose a stock item from this workspace.")
    product_list = "".join(
        f'<div class="entry"><a href="{_url(ws, "stock", product=p["id"])}">{esc(p["label"])}</a>'
        f'<small>{p["on_hand"]} on hand · {esc(p["kind"] or "Item")}</small></div>' for p in products
    )
    movements = conn.execute(
        "SELECT * FROM stock_movements WHERE workspace_id=? AND product_id=? ORDER BY date DESC,id DESC",
        (ws, chosen),
    )
    history = "".join(_entry(f"{m['date']} · {m['quantity']:+d}", m["source"] or "") for m in movements)
    offers = conn.execute(
        "SELECT * FROM supplier_offers WHERE workspace_id=? AND product_id=? AND unit_price_cents IS NOT NULL "
        "ORDER BY unit_price_cents,supplier,id", (ws, chosen),
    ).fetchall()
    quote_rows = []
    for offer in offers:
        details = [offer["observed_on"], offer["basis"], offer["source"]]
        regular = offer["regular_price_cents"]
        if regular is not None and regular != offer["unit_price_cents"]:
            details.append(f"Regular price {_money(regular)}")
        quote_rows.append(_entry(f"{offer['supplier']} · {_money(offer['unit_price_cents'])}",
                                 " · ".join(x for x in details if x)))
    proposals = conn.execute("""
        SELECT d.quantity, d.offer_id, o.supplier, o.unit_price_cents FROM restock_drafts d
        JOIN supplier_offers o ON o.id=d.offer_id AND o.workspace_id=d.workspace_id AND o.product_id=d.product_id
        WHERE d.workspace_id=? AND d.product_id=? AND d.status='draft'
        ORDER BY d.created_at DESC,d.rowid DESC LIMIT 1
    """, (ws, chosen)).fetchone()
    draft_form = ""
    if offers:
        pairs = [(o["id"], f"{o['supplier']} · {_money(o['unit_price_cents'])}") for o in offers]
        qty = proposals["quantity"] if proposals else max(1, (prod["target_quantity"] or 0) - prod["on_hand"])
        selected_offer = proposals["offer_id"] if proposals else ""
        draft_form = _form(ws, "stock", "restock", _hidden("product", chosen)
            + f'<label class="field">Supplier quote<select name="offer">{_options(pairs, selected_offer)}</select></label>'
            + f'<label class="field">Quantity<input required name="quantity" type="number" min="1" value="{qty}"></label>',
            "Save restock draft")
    draft_summary = ""
    if proposals:
        total = proposals["quantity"] * proposals["unit_price_cents"]
        draft_summary = _entry(f"Saved draft · {proposals['quantity']} × {proposals['supplier']}",
                               f"{_money(total)} before tax")
    return ('<div class="cols"><div class="stack">' + _box("Inventory", product_list)
        + _box("Stock movements", history or "<p>No movements recorded.</p>") + '</div><div class="stack">'
        + _box(prod["label"], f'<p>{prod["on_hand"]} on hand · {esc(prod["unit"] or "each")}</p>'
               + ("".join(quote_rows) or "<p>No supplier quotes on file.</p>") + draft_form + draft_summary) + '</div></div>')


def _restock(conn, ws, fields):
    product, offer = one(fields, "product"), one(fields, "offer")
    try:
        quantity = int(one(fields, "quantity"))
    except (ValueError, TypeError):
        raise ValueError("Enter a positive whole-number quantity.") from None
    if not 0 < quantity <= 2**63 - 1:
        raise ValueError("Enter a valid, positive whole-number quantity.")
    valid = conn.execute("""
        SELECT 1 FROM supplier_offers o JOIN products p ON p.id=o.product_id AND p.workspace_id=o.workspace_id
        WHERE o.workspace_id=? AND o.product_id=? AND o.id=? AND o.unit_price_cents IS NOT NULL
    """, (ws, product, offer)).fetchone()
    if not valid:
        raise ValueError("Choose an available supplier quote for this stock item.")
    latest = conn.execute("SELECT id FROM restock_drafts WHERE workspace_id=? AND product_id=? AND status='draft' "
                          "ORDER BY created_at DESC,rowid DESC LIMIT 1", (ws, product)).fetchone()
    draft_id = latest["id"] if latest else _source_id(ws, "DRAFT", product)
    conn.execute("""
        INSERT INTO restock_drafts(id,workspace_id,product_id,offer_id,quantity) VALUES(?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET offer_id=excluded.offer_id,quantity=excluded.quantity,created_at=datetime('now')
    """, (draft_id, ws, product, offer, quantity))
    return path(ws, "stock", product=product)


def _daily(conn, ws, q):
    company = conn.execute("SELECT demo_date,timezone FROM workspaces WHERE id=?", (ws,)).fetchone()
    day = one(q, "date", workspace_today(company).isoformat())
    try:
        day = date.fromisoformat(day).isoformat()
    except (ValueError, TypeError):
        raise ValueError("Choose a valid date.") from None
    receipts = conn.execute("SELECT * FROM receipts WHERE workspace_id=? AND date=? ORDER BY id",
                            (ws, day)).fetchall()
    trips = conn.execute("SELECT * FROM trips WHERE workspace_id=? AND date=? ORDER BY id", (ws, day))
    kilometers, logs = 0, []
    for trip in trips:
        start, end = trip["odometer_start_km"], trip["odometer_end_km"]
        reading = "Odometer reading incomplete"
        if start is not None and end is not None and end >= start:
            kilometers += end - start
            reading = f"{end - start} km · {start:,} → {end:,} km"
        logs.append(_entry(reading, " · ".join(x for x in (trip["work_order_id"], trip["source"]) if x)))
    payments = "".join(_entry(_money(r["amount_cents"]),
        " · ".join(x for x in (r["id"], r["work_order_id"], r["source"]) if x)) for r in receipts)
    return (f'<form method="get" action="{_url(ws, "daily")}"><label class="field">Operating date'
            f'<input required name="date" type="date" value="{esc(day)}"></label><button class="outline">View date</button></form>'
            '<div class="cols">' + _box("Payments received", f'<h2>{_money(sum(r["amount_cents"] for r in receipts))}</h2>'
                + (payments or "<p>No receipts on this date.</p>"))
            + _box("Distance driven", f'<h2>{kilometers:,} km</h2>' + ("".join(logs) or "<p>No trips on this date.</p>")) + '</div>')


def _knowledge(conn, ws):
    entries = conn.execute("""
        SELECT k.*,n.text AS source_text,t.name AS approver FROM knowledge_entries k
        LEFT JOIN source_notes n ON n.id=k.source_id AND n.workspace_id=k.workspace_id
        LEFT JOIN technicians t ON t.id=k.approved_by_technician_id AND t.workspace_id=k.workspace_id
        WHERE k.workspace_id=? ORDER BY (k.status='proposed') DESC,k.created_at DESC,k.id
    """, (ws,))
    technicians = conn.execute("SELECT id,name FROM technicians WHERE workspace_id=? ORDER BY name,id", (ws,))
    staff = _options([(t["id"], t["name"]) for t in technicians])
    cards = []
    for row in entries:
        detail = " · ".join(str(x) for x in (row["status"].capitalize(), row["approver"], row["workflow_id"], row["step"]) if x)
        body = _entry(row["text"], detail)
        if row["source_text"]:
            body += f'<details><summary>Source note · {esc(row["source_id"])}</summary><p>{esc(row["source_text"])}</p></details>'
        if row["status"] == "proposed" and staff:
            body += _form(ws, "knowledge", "approve", _hidden("entry", row["id"])
                + f'<label class="field">Reminder<textarea required name="text">{esc(row["text"])}</textarea></label>'
                + f'<label class="field">Approving technician<select name="approver">{staff}</select></label>',
                "Approve reminder")
        elif row["status"] == "proposed":
            body += '<p class="context">Approval needs a technician on the company roster.</p>'
        cards.append(body)
    notes = conn.execute("SELECT id,text FROM source_notes WHERE workspace_id=? ORDER BY created_at DESC,id", (ws,))
    note_options = _options([(n["id"], f'{n["id"]} · {n["text"][:72]}') for n in notes])
    propose = (f'<p><a href="{_url(ws, "import")}">Add a source note</a> to propose a reminder.</p>')
    if note_options:
        propose = _form(ws, "knowledge", "propose",
            f'<label class="field">Field note<select name="note">{note_options}</select></label>'
            '<label class="field">Proposed reminder<textarea required name="text"></textarea></label>', "Save for review")
    return '<div class="cols">' + _box("Reminders", "".join(cards) or "<p>No company reminders yet.</p>") + _box("Propose a reminder", propose) + '</div>'


def _save_knowledge(conn, ws, fields):
    text = one(fields, "text").strip()
    if not text:
        raise ValueError("Enter the reminder text.")
    action = one(fields, "action")
    if action == "approve":
        approver = one(fields, "approver")
        updated = conn.execute("""
            UPDATE knowledge_entries SET status='approved',text=?,approved_by_technician_id=?
            WHERE workspace_id=? AND id=? AND status='proposed'
            AND EXISTS(SELECT 1 FROM technicians WHERE workspace_id=? AND id=?)
        """, (text, approver, ws, one(fields, "entry"), ws, approver))
        if not updated.rowcount:
            raise ValueError("Choose a proposed reminder and a technician from this workspace.")
    elif action == "propose":
        note = one(fields, "note")
        source = conn.execute("SELECT site_id FROM source_notes WHERE workspace_id=? AND id=?", (ws, note)).fetchone()
        if not source:
            raise ValueError("Select a field note from this workspace.")
        kb_id = _source_id(ws, "KB", json.dumps([note, text]))
        conn.execute("INSERT OR IGNORE INTO knowledge_entries(id,workspace_id,source_id,site_id,text) VALUES(?,?,?,?,?)",
                     (kb_id, ws, note, source["site_id"], text))
    else:
        raise ValueError("Choose a reminder action.")
    return path(ws, "knowledge")


def _agents(conn, ws):
    agents = conn.execute("SELECT * FROM agents WHERE workspace_id=? ORDER BY provider,name", (ws,))
    cards = []
    primary_pages = {"AGENT-INTAKE": "intake", "AGENT-REGIONAL": "equipment"}
    for agent in agents:
        content = _entry(agent["scope"] or "", agent["provider"] or "")
        if agent["provider"] == "Third-party demo":
            connected = bool(agent["connected"])
            content += f'<p>Local demo connection · {"Connected" if connected else "Disconnected"}</p>'
            if connected:
                offers = conn.execute("""
                    SELECT p.label,o.supplier,o.unit_price_cents FROM supplier_offers o
                    JOIN products p ON p.id=o.product_id AND p.workspace_id=o.workspace_id
                    WHERE o.workspace_id=? AND o.unit_price_cents IS NOT NULL ORDER BY p.label,o.unit_price_cents LIMIT 3
                """, (ws,))
                content += "".join(_entry(o["label"], f"{o['supplier']} · {_money(o['unit_price_cents'])}") for o in offers)
            content += _form(ws, "agents", "connection", _hidden("agent", agent["id"])
                + _hidden("connected", "0" if connected else "1"), "Disconnect" if connected else "Connect local demo")
        elif agent["id"] in primary_pages:
            content += f'<a class="outline" href="{_url(ws, primary_pages[agent["id"]])}">Open agent</a>'
        cards.append(_box(agent["name"], content))
    plan = conn.execute("SELECT * FROM subscription_concepts WHERE workspace_id=? ORDER BY id LIMIT 1", (ws,)).fetchone()
    if plan:
        cards.append(_box(f"{plan['cadence']} plan · {plan['status']}", f'<p>{esc(plan["description"])}</p>'))
    return '<div class="stack">' + ("".join(cards) or _box("Workspace agents", "<p>No agents configured.</p>")) + '</div>'


def _source_id(ws, kind, content):
    digest = hashlib.sha256(json.dumps([ws, content], ensure_ascii=False).encode()).hexdigest()
    return f"{kind}-{digest[:24]}"


def _new(prefix):
    return f"{prefix}-{uuid.uuid4().hex}"


def _import_page(conn, ws, q):
    csv_form = _form(ws, "import", "review", '<label class="field">CSV with a header row'
        '<textarea required name="csv" rows="6" placeholder="Customer,Address,Appliance,Model"></textarea></label>',
        "Review columns and rows")
    note_form = _form(ws, "import", "note", '<label class="field">Service note or customer message'
        '<textarea required name="text" rows="4"></textarea></label>', "Save source note")
    history = conn.execute("SELECT id,source_type,created_at FROM import_sources WHERE workspace_id=? ORDER BY created_at DESC,id", (ws,))
    records = "".join(f'<div class="entry"><a href="{_url(ws, "import", source=r["id"])}">'
        f'{esc(r["source_type"].replace("_", " ").upper())} · {esc(r["created_at"])}</a><small>{esc(r["id"])}</small></div>' for r in history)
    source_id = one(q, "source")
    if source_id:
        row = conn.execute("SELECT * FROM import_sources WHERE workspace_id=? AND id=?", (ws, source_id)).fetchone()
        if not row:
            raise ValueError("Choose an import from this workspace.")
        source_detail = row["id"]
        if row["source_type"] == "csv" and row["import_result"]:
            imported = json.loads(row["import_result"])
            source_detail += f" · {len(imported)} new customer or equipment records"
        records = _entry("Saved source", source_detail) + f'<details><summary>View original source</summary><pre>{esc(row["raw_content"] or "")}</pre></details>' + records
    return ('<div class="stack"><div class="cols">' + _box("Customer records", csv_form) + _box("Field note", note_form)
        + '</div>' + _box("Import history", records or "<p>No imports recorded.</p>") + '</div>')


CSV_COLUMNS = {
    "customer": ("Customer name", ("customer", "name", "customer name", "household")),
    "address": ("Service address", ("address", "service address")),
    "appliance": ("Appliance type (optional)", ("appliance", "type", "appliance type")),
    "model": ("Model number (optional)", ("model", "model number")),
}


def _parse_csv(content):
    try:
        reader = csv.reader(io.StringIO(content, newline=""), strict=True)
        header = [col.strip() for col in next(reader, [])]
        if not header or not all(header) or len(set(header)) != len(header):
            raise ValueError("Use one distinct, nonempty name for each CSV column.")
        rows = []
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            if len(row) != len(header):
                raise ValueError(f"CSV line {reader.line_num} has a different number of columns than the header.")
            rows.append(dict(zip(header, (cell.strip() for cell in row))))
    except csv.Error as exc:
        raise ValueError(f"Check the CSV format: {exc}.") from exc
    if not rows:
        raise ValueError("Paste a CSV header and at least one customer record.")
    return header, rows


def _review(ws, content, header, rows):
    controls = _hidden("csv", content)
    for key, (label, aliases) in CSV_COLUMNS.items():
        required = key in {"customer", "address"}
        selected = next((col for col in header if col.lower().replace("_", " ") in aliases), "")
        pairs = [("", "Choose a column" if required else "Skip column")] + [(col, col) for col in header]
        options = _options(pairs, selected)
        controls += f'<label class="field">{label}<select name="{key}"{" required" if required else ""}>{options}</select></label>'
    head = "".join(f'<th scope="col">{esc(col)}</th>' for col in header)
    body = "".join("<tr>" + "".join(f"<td>{esc(row[col])}</td>" for col in header) + "</tr>" for row in rows[:5])
    preview = f'<table><caption>First {min(5,len(rows))} of {len(rows)} records</caption><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'
    return TITLES["import"], _box("Review customer records", preview + _form(ws, "import", "confirm", controls, "Confirm import"))


def _import_records(conn, ws, content, header, rows, fields):
    mapping = {key: one(fields, key) for key in CSV_COLUMNS}
    chosen = [col for col in mapping.values() if col]
    if not mapping["customer"] or not mapping["address"] or set(chosen) - set(header) or len(set(chosen)) != len(chosen):
        raise ValueError("Choose distinct CSV columns for the customer and address and any optional fields.")
    if mapping["model"] and not mapping["appliance"]:
        raise ValueError("Choose an appliance type column to import model numbers.")
    for index, row in enumerate(rows, 1):
        if not row[mapping["customer"]] or not row[mapping["address"]]:
            raise ValueError(f"Customer and service address are required for record {index}.")
        if row.get(mapping["model"]) and not row.get(mapping["appliance"]):
            raise ValueError(f"Provide an appliance type for the model on record {index}.")
    source = _source_id(ws, "IMPORT", content)
    # Reserve the source before creating dependent records, including on concurrent retries.
    registered = conn.execute("INSERT OR IGNORE INTO import_sources(id,workspace_id,source_type,raw_content) VALUES(?,?,'csv',?)",
                              (source, ws, content))
    if not registered.rowcount:
        return source
    imported = []
    for index, row in enumerate(rows, 1):
        name, address = row[mapping["customer"]], row[mapping["address"]]
        site = conn.execute("""
            SELECT s.id FROM sites s JOIN customers c ON c.id=s.customer_id AND c.workspace_id=s.workspace_id
            WHERE s.workspace_id=? AND trim(s.service_address)=? COLLATE NOCASE AND trim(c.name)=? COLLATE NOCASE
            ORDER BY s.id LIMIT 1
        """, (ws, address, name)).fetchone()
        if site:
            site_id = site["id"]
        else:
            customer, site_id = _new("C-IMP"), _new("S-IMP")
            conn.execute("INSERT INTO customers(id,workspace_id,name) VALUES(?,?,?)", (customer, ws, name))
            conn.execute("INSERT INTO sites(id,workspace_id,customer_id,name,service_address) VALUES(?,?,?,?,?)",
                         (site_id, ws, customer, name, address))
        ap_type, model = row.get(mapping["appliance"], ""), row.get(mapping["model"], "")
        existing = conn.execute("SELECT id FROM appliances WHERE workspace_id=? AND site_id=? "
            "AND type=? COLLATE NOCASE AND COALESCE(model,'')=? COLLATE NOCASE LIMIT 1",
            (ws, site_id, ap_type, model)).fetchone() if ap_type else None
        if site and (not ap_type or existing):
            continue
        note = _new("NOTE-IMP")
        conn.execute("INSERT INTO source_notes(id,workspace_id,site_id,author_role,text) VALUES(?,?,?,'CSV import',?)",
            (note, ws, site_id, f"{source}, record {index}: {json.dumps(row, ensure_ascii=False)}"))
        if ap_type and not existing:
            conn.execute("INSERT INTO appliances(id,workspace_id,site_id,type,model,model_source_id) VALUES(?,?,?,?,?,?)",
                         (_new("AP-IMP"), ws, site_id, ap_type, model or None, note if model else None))
        imported.append({"customer": name, "address": address})
    conn.execute("UPDATE import_sources SET import_result=? WHERE workspace_id=? AND id=?", (json.dumps(imported), ws, source))
    return source


def _save_import(conn, ws, fields):
    action = one(fields, "action")
    if action == "note":
        content = one(fields, "text").strip()
        if not content:
            raise ValueError("Enter the source note.")
        source = _source_id(ws, "NOTE-PASTE", content)
        conn.execute("INSERT OR IGNORE INTO import_sources(id,workspace_id,source_type,raw_content) VALUES(?,?,'pasted_note',?)",
                     (source, ws, content))
        conn.execute("INSERT OR IGNORE INTO source_notes(id,workspace_id,author_role,text) VALUES(?,?,'Pasted note',?)",
                     (source, ws, content))
    elif action in {"review", "confirm"}:
        content = one(fields, "csv").lstrip("\ufeff").replace("\r\n", "\n").strip()
        header, rows = _parse_csv(content)
        if action == "review":
            return _review(ws, content, header, rows)
        prior = conn.execute("SELECT id FROM import_sources WHERE workspace_id=? AND source_type='csv' AND raw_content=? LIMIT 1",
                             (ws, content)).fetchone()
        source = prior["id"] if prior else _import_records(conn, ws, content, header, rows, fields)
    else:
        raise ValueError("Choose a valid import action.")
    return path(ws, "import", source=source)


def show(conn, ws, page, q):
    if page == "stock":
        html = _stock(conn, ws, q)
    elif page == "daily":
        html = _daily(conn, ws, q)
    elif page == "knowledge":
        html = _knowledge(conn, ws)
    elif page == "agents":
        html = _agents(conn, ws)
    elif page == "import":
        html = _import_page(conn, ws, q)
    else:
        raise ValueError("Unknown operations page.")
    return TITLES[page], html


def submit(conn, ws, page, fields):
    if page == "stock" and one(fields, "action") == "restock":
        return _restock(conn, ws, fields)
    if page == "import":
        return _save_import(conn, ws, fields)
    if page == "knowledge":
        return _save_knowledge(conn, ws, fields)
    if page == "agents" and one(fields, "action") == "connection":
        state = one(fields, "connected")
        if state not in {"0", "1"}:
            raise ValueError("Choose a valid connection state.")
        changed = conn.execute("UPDATE agents SET connected=? WHERE id=? AND workspace_id=? AND provider='Third-party demo'",
                               (int(state), one(fields, "agent"), ws))
        if not changed.rowcount:
            raise ValueError("Choose a local demo connection from this workspace.")
        return path(ws, "agents")
    raise ValueError("Choose an available page action.")
