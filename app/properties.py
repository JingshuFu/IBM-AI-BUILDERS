"""Customers and Properties module."""

import json
import streamlit as st


def render(conn, workspace_id):
    st.header("Customers & properties")

    customers = conn.execute(
        "SELECT * FROM customers WHERE workspace_id=? ORDER BY name",
        (workspace_id,)
    ).fetchall()

    if not customers:
        st.info("No customers yet. Complete Founder setup to add the first household.")
        return

    for cust in customers:
        with st.expander(f"**{cust['name']}** (`{cust['id']}`)"):
            sites = conn.execute(
                "SELECT * FROM sites WHERE customer_id=? AND workspace_id=?",
                (cust["id"], workspace_id)
            ).fetchall()
            for site in sites:
                st.write(f"### 📍 {site['name']}")
                st.write(f"**Address:** {site['service_address']}")

                # Property context
                ctx = conn.execute(
                    "SELECT * FROM property_contexts WHERE site_id=? AND workspace_id=?",
                    (site["id"], workspace_id)
                ).fetchone()
                if ctx:
                    if ctx["built_year_value"]:
                        st.write(f"**Built:** {ctx['built_year_value']}")
                        st.caption(f"Source: {ctx['built_year_source']} · Checked {ctx['built_year_checked']}")
                    if ctx["contractor_value"]:
                        st.write(f"**Contractor:** {ctx['contractor_value']}")
                        st.caption(f"Source: {ctx['contractor_source']}")
                    if ctx["community_value"]:
                        st.write(f"**Community:** {ctx['community_value']}")
                        st.caption(f"Source: {ctx['community_source']}")

                    # Reference cases
                    case_ids = json.loads(ctx["reference_case_ids"] or "[]")
                    if case_ids:
                        st.write("**Similar cases:**")
                        for case_id in case_ids:
                            case = conn.execute(
                                "SELECT * FROM reference_cases WHERE id=? AND workspace_id=?",
                                (case_id, workspace_id)
                            ).fetchone()
                            if case:
                                st.info(f"**{case['id']}** ({case['recorded_on']}): {case['summary']}")
                                st.caption(f"Intake check: {case['intake_check']}")
                                st.caption(f"Source: {case['source']}")

                # Appliances
                appliances = conn.execute(
                    "SELECT * FROM appliances WHERE site_id=? AND workspace_id=?",
                    (site["id"], workspace_id)
                ).fetchall()
                if appliances:
                    st.write("**Appliances:**")
                    for ap in appliances:
                        model_txt = f"**{ap['model']}**" if ap["model"] else "**unknown** (photo pending)"
                        source_txt = ""
                        if ap["model_source_id"]:
                            note = conn.execute(
                                "SELECT * FROM source_notes WHERE id=?",
                                (ap["model_source_id"],)
                            ).fetchone()
                            if note:
                                source_txt = f" · Source: `{note['id']}` — {note['text'][:80]}..."
                        with st.container():
                            st.write(f"- **{ap['type']}** ({ap['location']}) · Model: {model_txt}{source_txt}")

                            # Prior work orders for this appliance
                            orders = conn.execute(
                                "SELECT * FROM work_orders WHERE appliance_id=? AND workspace_id=? ORDER BY service_date DESC",
                                (ap["id"], workspace_id)
                            ).fetchall()
                            if orders:
                                st.write(f"  **Prior work ({len(orders)}):**")
                                for wo in orders:
                                    tech_name = ""
                                    if wo["technician_id"]:
                                        tech = conn.execute(
                                            "SELECT name FROM technicians WHERE id=?",
                                            (wo["technician_id"],)
                                        ).fetchone()
                                        tech_name = f" · {tech['name']}" if tech else ""
                                    mat_txt = ""
                                    if wo["materials_used"]:
                                        mats = json.loads(wo["materials_used"])
                                        mat_txt = " · Materials: " + ", ".join(
                                            f"{m['item']} ×{m['quantity']}" for m in mats
                                        )
                                    st.write(f"  `{wo['id']}` · {wo['service_date']} · {wo['reported_symptom'][:50]}"
                                             f"{tech_name}{mat_txt} · {wo['status']}")
                                    if wo["field_note_id"]:
                                        note = conn.execute(
                                            "SELECT * FROM source_notes WHERE id=?",
                                            (wo["field_note_id"],)
                                        ).fetchone()
                                        if note:
                                            st.caption(f"  Field note `{note['id']}`: {note['text']}")
