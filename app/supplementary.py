"""Supplementary modules: Stock & Supplier, Daily Figures, Agent Catalog, Knowledge Base, CSV Import."""

import csv
import io
import json
import uuid

import streamlit as st


# ─── Stock & Supplier Offers ──────────────────────────────────────────────────

def render_stock(conn, workspace_id):
    st.header("Stock & supplier offers")

    products = conn.execute(
        "SELECT * FROM products WHERE workspace_id=? ORDER BY label",
        (workspace_id,)
    ).fetchall()

    if not products:
        st.info("No products on record. Add items via Founder setup or import.")
        return

    for prod in products:
        with st.expander(f"**{prod['label']}** (`{prod['id']}`) · {prod['kind']}"):
            # Current stock
            movements = conn.execute(
                "SELECT * FROM stock_movements WHERE workspace_id=? AND product_id=? ORDER BY date",
                (workspace_id, prod["id"])
            ).fetchall()
            on_hand = sum(m["quantity"] for m in movements)
            st.metric("On hand", f"{on_hand} {prod['unit'] or 'each'}")

            if movements:
                st.write("**Stock movements:**")
                for mov in movements:
                    sign = "+" if mov["quantity"] > 0 else ""
                    st.write(f"  {mov['date']} · {sign}{mov['quantity']} · {mov['source']}")

            # Supplier offers
            offers = conn.execute(
                "SELECT * FROM supplier_offers WHERE workspace_id=? AND product_id=? ORDER BY unit_price_cents",
                (workspace_id, prod["id"])
            ).fetchall()
            if offers:
                st.write("**Supplier offers** (sorted by price):")
                for offer in offers:
                    price = offer["unit_price_cents"] / 100
                    reg = offer["regular_price_cents"] / 100
                    discount = " 🏷️ Sale" if offer["unit_price_cents"] < offer["regular_price_cents"] else ""
                    st.write(
                        f"  **{offer['supplier']}** · CAD {price:.2f} (reg. CAD {reg:.2f}) "
                        f"· {offer['basis']}{discount}"
                    )
                    st.caption(f"  `{offer['id']}` · Observed: {offer['observed_on']} · Source: {offer['source']}")

            # Draft restock
            st.write("**Draft replenishment:**")
            draft = conn.execute(
                "SELECT * FROM restock_drafts WHERE workspace_id=? AND product_id=? ORDER BY created_at DESC LIMIT 1",
                (workspace_id, prod["id"])
            ).fetchone()

            with st.form(f"restock_{prod['id']}"):
                if offers:
                    offer_labels = {
                        f"{o['supplier']} · CAD {o['unit_price_cents']/100:.2f}": o["id"]
                        for o in offers
                    }
                    selected_offer_label = st.selectbox(
                        "Select offer", list(offer_labels.keys()),
                        key=f"offer_sel_{prod['id']}"
                    )
                    selected_offer_id = offer_labels[selected_offer_label]
                    selected_offer = next(o for o in offers if o["id"] == selected_offer_id)
                else:
                    selected_offer_id = None
                    selected_offer = None

                qty = st.number_input("Quantity to order", min_value=1, value=4, step=1,
                                      key=f"qty_{prod['id']}")
                save_btn = st.form_submit_button("Save draft")

            if save_btn and selected_offer:
                subtotal = selected_offer["unit_price_cents"] * qty / 100
                draft_id = f"DRAFT-{uuid.uuid4().hex[:6].upper()}"
                conn.execute(
                    """INSERT OR REPLACE INTO restock_drafts
                    (id,workspace_id,product_id,offer_id,quantity,status,created_at)
                    VALUES(?,?,?,?,?,'draft',datetime('now'))""",
                    (draft_id, workspace_id, prod["id"], selected_offer_id, qty)
                )
                conn.commit()
                st.success(
                    f"Draft saved · {qty} × {prod['label']} from **{selected_offer['supplier']}** "
                    f"= CAD {subtotal:.2f} before tax. On-hand stock unchanged."
                )
                st.caption(f"Offer: `{selected_offer['id']}` · Source: {selected_offer['source']}")

            if draft:
                offer_row = conn.execute(
                    "SELECT * FROM supplier_offers WHERE id=?", (draft["offer_id"],)
                ).fetchone() if draft["offer_id"] else None
                if offer_row:
                    subtotal = offer_row["unit_price_cents"] * draft["quantity"] / 100
                    st.info(
                        f"Existing draft: {draft['quantity']} × from **{offer_row['supplier']}** "
                        f"= CAD {subtotal:.2f} · On hand: {on_hand} {prod['unit'] or 'each'} (unchanged)"
                    )


# ─── Daily Operating Figures ──────────────────────────────────────────────────

def render_daily_figures(conn, workspace_id):
    st.header("Daily operating figures")

    ws = conn.execute("SELECT demo_date FROM workspaces WHERE id=?", (workspace_id,)).fetchone()
    demo_date = ws["demo_date"] if ws else "2026-12-10"

    selected = st.date_input("Select date",
                             value=__import__("datetime").date.fromisoformat(demo_date))
    date_str = selected.isoformat()

    # Payments
    receipts = conn.execute(
        "SELECT r.*, wo.id as wo_id FROM receipts r "
        "LEFT JOIN work_orders wo ON r.work_order_id=wo.id AND wo.workspace_id=r.workspace_id "
        "WHERE r.workspace_id=? AND r.date=?",
        (workspace_id, date_str)
    ).fetchall()
    total_cad = sum(r["amount_cents"] for r in receipts) / 100

    # Trips
    trips = conn.execute(
        "SELECT * FROM trips WHERE workspace_id=? AND date=?",
        (workspace_id, date_str)
    ).fetchall()
    total_km = sum(
        (t["odometer_end_km"] or 0) - (t["odometer_start_km"] or 0) for t in trips
    )

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Payments received", f"CAD {total_cad:.2f}")
    with col2:
        st.metric("Distance driven", f"{total_km} km")

    if receipts:
        st.subheader("Receipts")
        for r in receipts:
            st.write(f"`{r['id']}` · CAD {r['amount_cents']/100:.2f} · WO: `{r['wo_id'] or '—'}` · {r['source']}")

    if trips:
        st.subheader("Trip logs")
        for t in trips:
            km = (t["odometer_end_km"] or 0) - (t["odometer_start_km"] or 0)
            st.write(f"`{t['id']}` · {km} km · WO: `{t['work_order_id'] or '—'}` · {t['source']}")

    if not receipts and not trips:
        st.info(f"No payments or trips recorded for {date_str}. "
                "Booking or completing a visit alone adds no payment or trip.")


# ─── Agent Catalog ────────────────────────────────────────────────────────────

def render_agent_catalog(conn, workspace_id):
    st.header("Agent catalog")

    agents = conn.execute(
        "SELECT * FROM agents WHERE workspace_id=?", (workspace_id,)
    ).fetchall()

    if not agents:
        st.info("No agents configured.")
        return

    sub = conn.execute(
        "SELECT * FROM subscription_concepts WHERE workspace_id=?", (workspace_id,)
    ).fetchone()

    for agent in agents:
        is_third_party = agent["provider"] == "Third-party demo"
        connected = bool(agent["connected"])
        icon = "🔗" if connected else "⭕"
        with st.expander(f"{icon} **{agent['name']}** ({agent['provider']}) `{agent['id']}`"):
            st.write(f"**Scope:** {agent['scope']}")
            st.write(f"**Provider:** {agent['provider']}")

            if is_third_party:
                if connected:
                    # Show sample result
                    st.success("Connected · Local access active")
                    st.write("**Sample result (fixture-backed):**")
                    # Show from supplier offers as sample
                    offers = conn.execute(
                        "SELECT s.*, p.label FROM supplier_offers s "
                        "LEFT JOIN products p ON s.product_id=p.id "
                        "WHERE s.workspace_id=? LIMIT 3",
                        (workspace_id,)
                    ).fetchall()
                    for o in offers:
                        st.write(f"- {o['label']}: CAD {o['unit_price_cents']/100:.2f} · {o['supplier']}")
                    if st.button("Disconnect", key=f"disconnect_{agent['id']}"):
                        conn.execute(
                            "UPDATE agents SET connected=0 WHERE id=? AND workspace_id=?",
                            (agent["id"], workspace_id)
                        )
                        conn.commit()
                        st.rerun()
                else:
                    st.info("Not connected")
                    if st.button("Connect (local demo)", key=f"connect_{agent['id']}"):
                        conn.execute(
                            "UPDATE agents SET connected=1 WHERE id=? AND workspace_id=?",
                            (agent["id"], workspace_id)
                        )
                        conn.commit()
                        st.rerun()
            else:
                st.info(f"**{agent['provider']}** · Always available from navigation")

    # Subscription concept
    if sub:
        st.divider()
        st.subheader("Monthly plan (illustrative)")
        st.caption("⚠️ This is an **unpriced concept**. No payment or external service involved.")
        st.write(f"**Cadence:** {sub['cadence']}")
        st.write(f"**Status:** {sub['status']}")
        st.write(sub["description"])


# ─── Knowledge Base ───────────────────────────────────────────────────────────

def render_knowledge_base(conn, workspace_id):
    st.header("Knowledge base")

    entries = conn.execute(
        "SELECT * FROM knowledge_entries WHERE workspace_id=? ORDER BY status, created_at",
        (workspace_id,)
    ).fetchall()

    if not entries:
        st.info("No knowledge entries. Field reports can generate proposed reminders for review.")
        return

    for entry in entries:
        icon = "✅" if entry["status"] == "approved" else "🕐"
        with st.expander(f"{icon} `{entry['id']}` · {entry['text'][:60]}"):
            st.write(f"**Entry:** {entry['text']}")
            st.write(f"**Status:** {entry['status']}")
            if entry["approved_by_technician_id"]:
                tech = conn.execute(
                    "SELECT name FROM technicians WHERE id=?",
                    (entry["approved_by_technician_id"],)
                ).fetchone()
                st.write(f"**Approved by:** {tech['name'] if tech else entry['approved_by_technician_id']}")
            if entry["source_id"]:
                note = conn.execute(
                    "SELECT * FROM source_notes WHERE id=?", (entry["source_id"],)
                ).fetchone()
                if note:
                    st.caption(f"Source `{note['id']}`: {note['text']}")
            if entry["workflow_id"]:
                st.caption(f"Applies to workflow: {entry['workflow_id']}")
            if entry["step"]:
                st.caption(f"Step: {entry['step']}")

            # Allow approval of proposed entries
            if entry["status"] == "proposed":
                with st.form(f"approve_kb_{entry['id']}"):
                    edited_text = st.text_area("Edit before approving:", value=entry["text"])
                    techs = conn.execute(
                        "SELECT * FROM technicians WHERE workspace_id=?", (workspace_id,)
                    ).fetchall()
                    approver_map = {t["name"]: t["id"] for t in techs}
                    approver = st.selectbox("Approver", list(approver_map.keys()),
                                            key=f"approver_{entry['id']}")
                    approve_btn = st.form_submit_button("Approve and save")
                if approve_btn:
                    conn.execute(
                        """UPDATE knowledge_entries SET status='approved', text=?,
                        approved_by_technician_id=? WHERE id=? AND workspace_id=?""",
                        (edited_text, approver_map[approver], entry["id"], workspace_id)
                    )
                    conn.commit()
                    st.rerun()

    # Propose new entry from field note
    st.divider()
    st.subheader("Propose a new reminder from a field note")
    notes = conn.execute(
        "SELECT * FROM source_notes WHERE workspace_id=? ORDER BY created_at DESC",
        (workspace_id,)
    ).fetchall()
    if notes:
        note_opts = {f"`{n['id']}` — {n['text'][:60]}": n["id"] for n in notes}
        selected_note_label = st.selectbox("Select source note", list(note_opts.keys()))
        selected_note_id = note_opts[selected_note_label]
        note_text = next(n["text"] for n in notes if n["id"] == selected_note_id)

        proposed_text = st.text_area("Proposed reminder text",
                                      value=f"Based on this note: {note_text[:100]}")
        if st.button("Save as proposed"):
            kb_id = f"KB-{uuid.uuid4().hex[:6].upper()}"
            conn.execute(
                """INSERT INTO knowledge_entries(id,workspace_id,source_id,status,text)
                VALUES(?,?,?,'proposed',?)""",
                (kb_id, workspace_id, selected_note_id, proposed_text)
            )
            conn.commit()
            st.success(f"Saved as proposed: `{kb_id}`")
            st.rerun()


# ─── CSV Import ───────────────────────────────────────────────────────────────

def render_csv_import(conn, workspace_id):
    st.header("Import existing records")
    st.write("Import a customer CSV or paste a service note to bring existing records in.")

    tab1, tab2 = st.tabs(["CSV import", "Paste service note"])

    with tab1:
        uploaded = st.file_uploader("Upload customer CSV", type=["csv"])
        if uploaded:
            content = uploaded.read().decode("utf-8")
            source_id = f"IMPORT-{uuid.uuid4().hex[:8].upper()}"

            # Check if already imported
            existing = conn.execute(
                "SELECT * FROM import_sources WHERE id=? AND workspace_id=?",
                (source_id, workspace_id)
            ).fetchone()

            reader = csv.DictReader(io.StringIO(content))
            rows = list(reader)
            if not rows:
                st.warning("CSV is empty.")
                return

            st.write(f"**Preview** ({len(rows)} row(s)):")
            st.dataframe(rows[:5])

            # Column mapping
            columns = list(rows[0].keys())
            st.write("**Map columns:**")
            with st.form("csv_map"):
                name_col = st.selectbox("Customer name", columns, key="csv_name")
                addr_col = st.selectbox("Address", columns, key="csv_addr")
                ap_type_col = st.selectbox("Appliance type (optional)", ["(none)"] + columns, key="csv_ap")
                ap_model_col = st.selectbox("Model number (optional)", ["(none)"] + columns, key="csv_model")
                confirm_btn = st.form_submit_button("Review and import")

            if confirm_btn:
                imported = []
                for row in rows:
                    cust_id = f"C-IMP-{uuid.uuid4().hex[:6].upper()}"
                    site_id = f"S-IMP-{uuid.uuid4().hex[:6].upper()}"
                    name = row.get(name_col, "").strip()
                    addr = row.get(addr_col, "").strip()
                    if not name or not addr:
                        continue
                    conn.execute(
                        "INSERT OR IGNORE INTO customers(id,workspace_id,name) VALUES(?,?,?)",
                        (cust_id, workspace_id, name)
                    )
                    conn.execute(
                        "INSERT OR IGNORE INTO sites(id,workspace_id,customer_id,name,service_address) VALUES(?,?,?,?,?)",
                        (site_id, workspace_id, cust_id, name, addr)
                    )
                    if ap_type_col != "(none)":
                        ap_type = row.get(ap_type_col, "").strip()
                        ap_model = row.get(ap_model_col, "").strip() if ap_model_col != "(none)" else None
                        if ap_type:
                            ap_id = f"AP-IMP-{uuid.uuid4().hex[:6].upper()}"
                            # Save source row reference
                            note_id = f"NOTE-IMP-{uuid.uuid4().hex[:6].upper()}"
                            conn.execute(
                                "INSERT INTO source_notes(id,workspace_id,site_id,author_role,text) VALUES(?,?,?,'CSV import',?)",
                                (note_id, workspace_id, site_id, f"Imported row: {json.dumps(row)}")
                            )
                            conn.execute(
                                """INSERT OR IGNORE INTO appliances(id,workspace_id,site_id,type,model,model_source_id)
                                VALUES(?,?,?,?,?,?)""",
                                (ap_id, workspace_id, site_id, ap_type, ap_model or None, note_id)
                            )
                    imported.append({"customer": name, "address": addr})

                conn.execute(
                    "INSERT OR IGNORE INTO import_sources(id,workspace_id,source_type,raw_content,import_result) VALUES(?,?,?,?,?)",
                    (source_id, workspace_id, "csv", content, json.dumps(imported))
                )
                conn.commit()
                st.success(f"Imported {len(imported)} record(s). Source: `{source_id}`")
                for rec in imported[:5]:
                    st.write(f"- {rec['customer']} · {rec['address']}")

    with tab2:
        note_text = st.text_area("Paste service note or customer message:")
        if note_text.strip():
            source_id = f"NOTE-PASTE-{uuid.uuid4().hex[:6].upper()}"
            if st.button("Save note"):
                conn.execute(
                    "INSERT OR IGNORE INTO source_notes(id,workspace_id,author_role,text) VALUES(?,?,'Pasted note',?)",
                    (source_id, workspace_id, note_text.strip())
                )
                conn.execute(
                    "INSERT OR IGNORE INTO import_sources(id,workspace_id,source_type,raw_content) VALUES(?,?,'pasted_note',?)",
                    (source_id, workspace_id, note_text.strip())
                )
                conn.commit()
                st.success(f"Note saved as `{source_id}`.")
