"""Team Follow-ups module."""

import streamlit as st


def render(conn, workspace_id):
    st.header("Team follow-ups")

    techs = conn.execute(
        "SELECT * FROM technicians WHERE workspace_id=?", (workspace_id,)
    ).fetchall()
    tech_map = {t["id"]: t["name"] for t in techs}

    # Filter by owner
    owner_options = ["All"] + [t["name"] for t in techs]
    owner_filter = st.selectbox("Filter by owner", owner_options)

    if owner_filter == "All":
        follow_ups = conn.execute(
            """SELECT fu.*, t.name as owner_name
            FROM follow_ups fu
            LEFT JOIN technicians t ON fu.owner_technician_id=t.id AND t.workspace_id=fu.workspace_id
            WHERE fu.workspace_id=? ORDER BY fu.status, fu.created_at""",
            (workspace_id,)
        ).fetchall()
    else:
        tech_id = next((t["id"] for t in techs if t["name"] == owner_filter), None)
        follow_ups = conn.execute(
            """SELECT fu.*, t.name as owner_name
            FROM follow_ups fu
            LEFT JOIN technicians t ON fu.owner_technician_id=t.id AND t.workspace_id=fu.workspace_id
            WHERE fu.workspace_id=? AND fu.owner_technician_id=? ORDER BY fu.status, fu.created_at""",
            (workspace_id, tech_id)
        ).fetchall() if tech_id else []

    if not follow_ups:
        st.info("No follow-ups found for this filter.")
        return

    for fu in follow_ups:
        status_icon = "🟢" if fu["status"] == "open" else "✅"
        owner_name = fu["owner_name"] or tech_map.get(fu["owner_technician_id"], fu["owner_technician_id"])
        with st.expander(f"{status_icon} **{owner_name}** · {fu['task'][:70]}... `{fu['id']}`"):
            st.write(f"**Task:** {fu['task']}")
            st.write(f"**Status:** {fu['status']}")
            st.write(f"**Owner:** {owner_name} (`{fu['owner_technician_id']}`)")

            if fu["work_order_id"]:
                wo = conn.execute(
                    "SELECT * FROM work_orders WHERE id=? AND workspace_id=?",
                    (fu["work_order_id"], workspace_id)
                ).fetchone()
                if wo:
                    st.write(f"**Linked order:** `{wo['id']}` · {wo['status']}")
                    site = conn.execute("SELECT * FROM sites WHERE id=?", (wo["site_id"],)).fetchone()
                    if site:
                        st.write(f"**Site:** {site['name']} — {site['service_address']}")
                    st.write(f"**Symptom:** {wo['reported_symptom'] or '—'}")
                    if wo["field_note_id"]:
                        note = conn.execute(
                            "SELECT * FROM source_notes WHERE id=?", (wo["field_note_id"],)
                        ).fetchone()
                        if note:
                            st.write(f"**Field note (`{note['id']}`):** {note['text']}")

            if fu["source_note_id"]:
                note = conn.execute(
                    "SELECT * FROM source_notes WHERE id=?", (fu["source_note_id"],)
                ).fetchone()
                if note:
                    st.caption(f"Source note `{note['id']}`: {note['text']}")

            # Mark as done
            if fu["status"] == "open":
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Mark complete", key=f"fu_done_{fu['id']}"):
                        conn.execute(
                            "UPDATE follow_ups SET status='done' WHERE id=? AND workspace_id=?",
                            (fu["id"], workspace_id)
                        )
                        conn.commit()
                        st.rerun()
