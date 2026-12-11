"""Company Workflows module."""

import json
import streamlit as st

PHOTO_RULE = {
    "trigger": "order_confirmation",
    "condition": "appliance_model is null",
    "action": "create_follow_up",
    "task": "Obtain a readable model-label photo for the appliance.",
    "owner_role": "Assigned by workflow"
}


def render(conn, workspace_id):
    st.header("Company workflows")

    workflows = conn.execute(
        "SELECT * FROM workflows WHERE workspace_id=? ORDER BY id",
        (workspace_id,)
    ).fetchall()

    if not workflows:
        st.info("No workflows saved for this company.")
        return

    techs = conn.execute(
        "SELECT * FROM technicians WHERE workspace_id=?", (workspace_id,)
    ).fetchall()
    tech_map = {t["id"]: t["name"] for t in techs}

    for wf in workflows:
        with st.expander(f"**{wf['name']}** (`{wf['id']}`)"):
            steps = json.loads(wf["steps"] or "[]")
            rules = json.loads(wf["confirmation_rules"] or "[]")

            st.write("**Steps:**")
            for i, step in enumerate(steps, 1):
                st.write(f"{i}. {step['action']} — *{step['role']}*")

            if rules:
                st.write("**Confirmation rules:**")
                for rule in rules:
                    owner_name = tech_map.get(rule.get("owner_technician_id"), rule.get("owner_technician_id", "—"))
                    st.write(f"- **{rule.get('trigger', '—')}**: {rule.get('task', '—')} → Owner: **{owner_name}**")
            else:
                st.caption("No confirmation rules configured.")

            # Allow editing VISIT-v1 to add photo rule and save as VISIT-v2
            if wf["id"] == "VISIT-v1":
                st.divider()
                st.write("**Add a confirmation rule**")
                st.write("Enable a step that requests an outstanding model-label photo on order confirmation.")

                with st.form(f"edit_wf_{wf['id']}"):
                    enable_photo = st.checkbox(
                        "Request model-label photo when appliance model is unknown at confirmation",
                        value=False
                    )
                    if techs:
                        tech_options = {t["name"]: t["id"] for t in techs}
                        selected_tech_name = st.selectbox(
                            "Assign this task to:", list(tech_options.keys())
                        )
                        selected_tech_id = tech_options[selected_tech_name]
                    else:
                        selected_tech_id = None
                        st.warning("No technicians found.")

                    submitted = st.form_submit_button("Save as VISIT-v2")

                if submitted and enable_photo and selected_tech_id:
                    _save_visit_v2(conn, workspace_id, steps, selected_tech_id, wf)
                elif submitted and not enable_photo:
                    st.warning("Enable the photo rule before saving.")

            # Show VISIT-v2 details clearly
            elif wf["id"] == "VISIT-v2":
                for rule in rules:
                    owner_id = rule.get("owner_technician_id")
                    owner_name = tech_map.get(owner_id, owner_id or "—")
                    st.success(
                        f"Photo rule active · Trigger: **{rule.get('trigger')}** · "
                        f"Condition: {rule.get('condition')} · Owner: **{owner_name}**"
                    )

    # Show which orders are on which workflow version
    st.divider()
    st.subheader("Orders by workflow version")
    orders = conn.execute(
        "SELECT id, workflow_id, status, service_date FROM work_orders WHERE workspace_id=?",
        (workspace_id,)
    ).fetchall()
    if orders:
        for wo in orders:
            st.write(f"`{wo['id']}` → {wo['workflow_id']} · {wo['status']}")
    else:
        st.info("No orders yet.")


def _save_visit_v2(conn, workspace_id, steps, tech_id, original_wf):
    existing_v2 = conn.execute(
        "SELECT id FROM workflows WHERE id='VISIT-v2' AND workspace_id=?",
        (workspace_id,)
    ).fetchone()
    rule = {**PHOTO_RULE, "owner_technician_id": tech_id}
    if not existing_v2:
        conn.execute(
            """INSERT INTO workflows(id,workspace_id,name,steps,confirmation_rules)
            VALUES('VISIT-v2',?,?,?,?)""",
            (workspace_id, "Repair visit", json.dumps(steps), json.dumps([rule]))
        )
    else:
        conn.execute(
            "UPDATE workflows SET confirmation_rules=? WHERE id='VISIT-v2' AND workspace_id=?",
            (json.dumps([rule]), workspace_id)
        )
    conn.commit()
    tech = conn.execute("SELECT name FROM technicians WHERE id=?", (tech_id,)).fetchone()
    name = tech["name"] if tech else tech_id
    st.success(f"Saved as VISIT-v2 · Photo rule owner: **{name}**. Reopen to verify.")
    st.rerun()
