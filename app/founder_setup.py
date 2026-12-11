"""Founder Setup module — industry-aware, configurable architecture.

Architecture
============
1.  Initial form: founder enters service description and team size.
2.  Industry detection: keyword matching (template fallback) or LLM call.
3.  Template customisation: founder edits suggested fields and workflow steps.
4.  Plan view: industry-specific steps, language and agent recommendations.
5.  Approval: founder approves the configuration; it is saved to business_config.

The module is split into pure functions (no Streamlit) and UI functions so that
the pure functions can be tested independently.
"""

from __future__ import annotations

import json
import os
import uuid
from urllib import parse, request as urlrequest

import streamlit as st

from industry_config import (
    INDUSTRY_TEMPLATES,
    INDUSTRY_DISPLAY_NAMES,
    IndustryTemplate,
    detect_industry,
    get_template,
    template_to_db_dict,
    template_from_db_dict,
)


# ---------------------------------------------------------------------------
# DB helpers — read / write business_config
# ---------------------------------------------------------------------------

def load_business_config(conn, workspace_id: str) -> IndustryTemplate | None:
    """Return the saved IndustryTemplate for a workspace, or None if not set."""
    row = conn.execute(
        "SELECT config_json, industry_id FROM business_config WHERE workspace_id=?",
        (workspace_id,),
    ).fetchone()
    if not row:
        return None
    try:
        d = json.loads(row["config_json"] or "{}")
        return template_from_db_dict(d)
    except Exception:
        return get_template(row["industry_id"])


def save_business_config(
    conn,
    workspace_id: str,
    template: IndustryTemplate,
    *,
    approved: bool = False,
    plan_source: str = "guided_template",
) -> None:
    config_json = json.dumps(template_to_db_dict(template))
    conn.execute(
        """INSERT INTO business_config
           (workspace_id, industry_id, config_json, approved, plan_source, updated_at)
           VALUES (?, ?, ?, ?, ?, datetime('now'))
           ON CONFLICT(workspace_id) DO UPDATE SET
               industry_id = excluded.industry_id,
               config_json = excluded.config_json,
               approved    = excluded.approved,
               plan_source = excluded.plan_source,
               updated_at  = excluded.updated_at""",
        (workspace_id, template.industry_id, config_json,
         1 if approved else 0, plan_source),
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Pure helpers — testable without Streamlit
# ---------------------------------------------------------------------------

def build_setup_plan(template: IndustryTemplate, has_hire: bool) -> list[dict]:
    """
    Return an ordered list of setup steps adapted to the given industry template.
    Steps are plain dicts with keys: id, action, owner, detail.
    The plan is universal (same keys for every industry) but content is
    generated from the template so each industry sees its own language.
    """
    client = template.client_label.capitalize()
    site = template.site_label
    job = template.job_noun
    symptom = template.symptom_label

    plan = [
        {
            "id": "step_describe",
            "action": "Describe your service and team" if has_hire else "Describe your service",
            "owner": "Founder",
            "detail": (
                f"Confirm what you offer, where you operate and who is on your team."
                if has_hire else
                f"Confirm what you offer and where you operate."
            ),
        },
        {
            "id": "step_records",
            "action": f"Decide what to record on the first {template.request_noun}",
            "owner": "Founder",
            "detail": (
                f"Review the suggested intake fields for a {template.display_name} business: "
                + ", ".join(f.label for f in template.intake_fields[:5])
                + (f", and {len(template.intake_fields)-5} more." if len(template.intake_fields) > 5 else ".")
            ),
        },
        {
            "id": "step_workflow",
            "action": f"Review and approve the starting {job} workflow",
            "owner": "Founder",
            "detail": (
                f"Open Company workflows to review the suggested steps for a {template.display_name} {job}."
            ),
        },
        {
            "id": "step_first_client",
            "action": f"Register the first {client_lc(client)}",
            "owner": "Founder",
            "detail": (
                f"Enter the {client_lc(client)} name, {site} address"
                + (f" and {symptom}" if symptom else "")
                + "."
            ),
        },
    ]

    if has_hire:
        plan.append(
            {
                "id": "step_roles",
                "action": "Confirm who does what with your first hire",
                "owner": "Founder",
                "detail": (
                    f"Decide who confirms bookings, carries out {job}s and owns follow-ups."
                ),
            }
        )

    plan.append(
        {
            "id": "step_agents",
            "action": "Review recommended AI agents",
            "owner": "Founder",
            "detail": (
                f"See which AI agents are suggested for a {template.display_name} business "
                "and decide which ones to activate."
            ),
        }
    )

    plan.append(
        {
            "id": "step_dashboard",
            "action": "Choose a starting dashboard",
            "owner": "Founder",
            "detail": "Pick the tools and figures to show on your home screen.",
        }
    )

    return plan


def client_lc(label: str) -> str:
    return label.lower()


# ---------------------------------------------------------------------------
# LLM hook — optional, clearly labelled
# ---------------------------------------------------------------------------

_LLM_SYSTEM_PROMPT = """\
You are a business setup assistant for a small service company operations platform.
Given the founder's service description, return a JSON object that describes their
business configuration. Use exactly this schema:

{
  "industry_id": string,         // one of: appliance_repair | landscaping | commercial_cleaning
  "intake_fields": [             // ordered list of fields to collect on the first request
    {"id": str, "label": str, "kind": "text|select|textarea|number|checkbox",
     "options": [str], "required": bool, "hint": str}
  ],
  "workflow_steps": [            // ordered steps for the main service workflow
    {"id": str, "action": str, "role": str, "detail": str}
  ]
}

Rules:
- Choose the industry_id that best matches the description.
- Adapt field labels and step actions to the specific business (not generic defaults).
- Keep intake_fields to 5–8 items; workflow_steps to 4–7 items.
- Return valid JSON only, no markdown fences, no extra text.
"""


def call_llm_for_industry_config(
    service_description: str,
    model_url: str,
    model_name: str,
) -> dict | None:
    """
    Call the configured LLM to generate an industry-specific configuration.
    Returns the parsed JSON dict, or None on any error.
    Callers are responsible for merging the result with the base template.
    """
    addr = parse.urlsplit(model_url)
    local = addr.scheme == "http" and addr.hostname in {"localhost", "127.0.0.1", "::1"}
    if not addr.hostname or not (addr.scheme == "https" or local):
        return None

    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": _LLM_SYSTEM_PROMPT},
            {"role": "user", "content": service_description},
        ],
        "temperature": 0,
    }
    headers = {"Content-Type": "application/json"}
    model_key = os.getenv("SETUP_MODEL_KEY") or os.getenv("INTAKE_MODEL_KEY")
    if model_key:
        headers["Authorization"] = f"Bearer {model_key}"

    import re
    try:
        req = urlrequest.Request(
            model_url,
            data=json.dumps(payload).encode(),
            headers=headers,
            method="POST",
        )
        with urlrequest.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read(131_072))
        content = body["choices"][0]["message"]["content"]
        content = re.sub(r"^```[a-z]*\n?", "", content.strip())
        content = re.sub(r"\n?```$", "", content.strip())
        return json.loads(content)
    except Exception:
        return None


def apply_llm_overrides(base: IndustryTemplate, llm_result: dict) -> IndustryTemplate:
    """
    Merge LLM output into a base template.
    Only fields / steps present in the LLM output are overwritten.
    Non-overridden parts (e.g. agents) fall back to the base template.
    """
    from industry_config import IntakeField, WorkflowStep

    merged = template_to_db_dict(base)
    if "industry_id" in llm_result:
        merged["industry_id"] = llm_result["industry_id"]
    if "intake_fields" in llm_result and llm_result["intake_fields"]:
        merged["intake_fields"] = llm_result["intake_fields"]
    if "workflow_steps" in llm_result and llm_result["workflow_steps"]:
        merged["workflow_steps"] = llm_result["workflow_steps"]
    return template_from_db_dict(merged)


# ---------------------------------------------------------------------------
# Main Streamlit render
# ---------------------------------------------------------------------------

def render(conn, workspace_id):
    ws_row = conn.execute(
        "SELECT * FROM workspaces WHERE id=?", (workspace_id,)
    ).fetchone()
    is_sample = ws_row and ws_row["is_sample"]
    setup = conn.execute(
        "SELECT * FROM founder_setup WHERE workspace_id=?", (workspace_id,)
    ).fetchone()
    biz_config = conn.execute(
        "SELECT * FROM business_config WHERE workspace_id=?", (workspace_id,)
    ).fetchone()

    st.header("Founder setup")

    if is_sample:
        st.info("**Sample company** · Maple Leaf Appliance Repair · Toronto")

    # Step 0 — initial form (no setup row yet)
    if not setup:
        _render_initial_form(conn, workspace_id)
        return

    # Load business config — create from founder answers if missing
    template = load_business_config(conn, workspace_id)
    if template is None:
        template = get_template(detect_industry(setup["service"] or ""))
        save_business_config(conn, workspace_id, template, approved=False)
        biz_config = conn.execute(
            "SELECT * FROM business_config WHERE workspace_id=?", (workspace_id,)
        ).fetchone()

    team_stage = setup["team_stage"] or ""
    has_hire = "hire" in team_stage.lower()
    plan = build_setup_plan(template, has_hire)
    completed_steps = json.loads(setup["completed_steps"] or "[]")

    plan_source = biz_config["plan_source"] if biz_config else "guided_template"
    approved = bool(biz_config["approved"]) if biz_config else False

    # Industry badge
    _render_industry_badge(template, plan_source)

    st.subheader("Your setup plan")

    for step in plan:
        done = step["id"] in completed_steps
        icon = "✅" if done else "⬜"
        with st.expander(f"{icon} {step['action']}  —  {step['owner']}"):
            st.write(step["detail"])
            dispatch_step(
                conn, workspace_id, step, done, completed_steps, setup, template
            )

    # Plan approval
    st.divider()
    if not approved:
        st.warning(
            "Review each step above, customise the intake fields and workflow steps, "
            "then approve this plan."
        )
        if st.button("✅ Approve this plan and configuration", type="primary"):
            conn.execute(
                "UPDATE founder_setup SET plan_approved=1, updated_at=datetime('now') "
                "WHERE workspace_id=?",
                (workspace_id,),
            )
            save_business_config(conn, workspace_id, template,
                                  approved=True, plan_source=plan_source)
            st.success("Configuration approved.")
            st.rerun()
    else:
        done_count = len(completed_steps)
        total = len(plan)
        next_step = next((s for s in plan if s["id"] not in completed_steps), None)
        st.success(f"Configuration approved · {done_count}/{total} steps complete.")
        if next_step:
            st.info(f"**Next action:** {next_step['action']}")

    # Saved records
    _render_saved_clients(conn, workspace_id, template)


# ---------------------------------------------------------------------------
# Step dispatcher — calls the right sub-renderer for each step
# ---------------------------------------------------------------------------

def dispatch_step(conn, workspace_id, step, done, completed_steps, setup, template):
    sid = step["id"]
    if sid == "step_describe":
        _render_describe_form(conn, workspace_id, sid, done, completed_steps, setup)
    elif sid == "step_records":
        _render_records_step(conn, workspace_id, sid, done, completed_steps, template)
    elif sid == "step_workflow":
        _render_workflow_step(conn, workspace_id, sid, done, completed_steps, template)
    elif sid == "step_first_client":
        _render_first_client_form(
            conn, workspace_id, sid, done, completed_steps, setup, template
        )
    elif sid == "step_roles":
        _render_roles_form(conn, workspace_id, sid, done, completed_steps, setup)
    elif sid == "step_agents":
        _render_agents_step(conn, workspace_id, sid, done, completed_steps, template)
    elif sid == "step_dashboard":
        st.write("Open **Customize dashboard** to choose what appears on your home screen.")
        if not done:
            if st.button("Mark as done", key="mark_step_dashboard"):
                _mark_step(conn, workspace_id, sid, completed_steps)
                st.rerun()
    else:
        if not done:
            if st.button("Mark complete", key=f"mark_gen_{sid}"):
                _mark_step(conn, workspace_id, sid, completed_steps)
                st.rerun()


# ---------------------------------------------------------------------------
# Sub-renderers
# ---------------------------------------------------------------------------

def _render_industry_badge(template: IndustryTemplate, plan_source: str):
    source_label = "⚡ AI-generated" if plan_source == "live_model" else "📋 Template"
    st.caption(
        f"Industry: **{template.display_name}** · "
        f"{source_label} · "
        f"Client: {template.client_label} · "
        f"Job: {template.job_noun}"
    )


def _render_initial_form(conn, workspace_id):
    st.write("Answer a few questions to build your setup plan.")
    with st.form("founder_initial"):
        service = st.text_area(
            "What service do you offer?",
            value="",
            placeholder="e.g. Residential appliance repair, Commercial landscaping, Office cleaning",
        )
        team_stage = st.selectbox(
            "Your current team",
            ["Solo founder", "Owner with a first hire"],
        )
        channels = st.multiselect(
            "How do requests arrive?",
            ["Phone", "SMS", "Email", "Walk-in"],
            default=["Phone", "SMS"],
        )
        existing = st.text_input(
            "What do you already record?",
            value="",
            placeholder="e.g. Customer names and addresses",
        )
        handoff = st.text_area(
            "How does work move between roles?",
            value="",
            placeholder="e.g. I confirm bookings. Jamie carries out the work.",
        )
        submitted = st.form_submit_button("Build my setup plan")

    if submitted:
        if not service.strip():
            st.warning("Enter a service description to continue.")
            return

        # Detect industry from description
        industry_id = detect_industry(service)
        base_template = get_template(industry_id)
        plan_source = "guided_template"

        # Try LLM if configured
        model_url = os.getenv("SETUP_MODEL_URL")
        model_name = os.getenv("SETUP_MODEL_NAME")
        if model_url and model_name:
            llm_result = call_llm_for_industry_config(service, model_url, model_name)
            if llm_result:
                base_template = apply_llm_overrides(base_template, llm_result)
                plan_source = "live_model"

        conn.execute(
            """INSERT OR REPLACE INTO founder_setup
            (workspace_id, service, team_stage, request_channels, existing_records,
             handoff, plan_approved, plan_source, completed_steps, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, '[]', datetime('now'))""",
            (
                workspace_id, service, team_stage,
                json.dumps(channels), existing, handoff, plan_source,
            ),
        )
        save_business_config(
            conn, workspace_id, base_template, approved=False, plan_source=plan_source
        )
        st.rerun()


def _render_describe_form(conn, workspace_id, step_id, done, completed_steps, setup):
    if done:
        st.write(f"Service: {setup['service']}")
        st.write(f"Team: {setup['team_stage']}")
        return
    with st.form("describe_form"):
        service = st.text_area("Service description", value=setup["service"] or "")
        team_stage = st.selectbox(
            "Team stage",
            ["Solo founder", "Owner with a first hire"],
            index=1 if "hire" in (setup["team_stage"] or "").lower() else 0,
        )
        submitted = st.form_submit_button("Save and mark complete")
    if submitted:
        conn.execute(
            "UPDATE founder_setup SET service=?, team_stage=?, updated_at=datetime('now') "
            "WHERE workspace_id=?",
            (service, team_stage, workspace_id),
        )
        conn.commit()
        _mark_step(conn, workspace_id, step_id, completed_steps)
        st.rerun()


def _render_records_step(conn, workspace_id, step_id, done, completed_steps, template):
    """Show the intake fields for this industry with inline add/remove/edit."""
    biz = conn.execute(
        "SELECT config_json FROM business_config WHERE workspace_id=?", (workspace_id,)
    ).fetchone()
    current = template_from_db_dict(json.loads(biz["config_json"])) if biz else template

    st.write(
        f"These fields will be collected when a {current.client_label} first makes a "
        f"{current.request_noun}. Remove any that do not apply to your business, "
        "or add your own."
    )

    # Display current fields
    for f in current.intake_fields:
        req_txt = " *(required)*" if f.required else " *(optional)*"
        st.write(f"• **{f.label}**{req_txt} — `{f.kind}`"
                 + (f" — {f.hint}" if f.hint else ""))

    with st.expander("✏️ Customise intake fields"):
        with st.form(f"edit_fields_{step_id}"):
            new_field_label = st.text_input("Add a new field — label", key="new_field_label")
            new_field_kind = st.selectbox(
                "Field type", ["text", "textarea", "select", "number", "checkbox"],
                key="new_field_kind"
            )
            new_field_hint = st.text_input("Hint (optional)", key="new_field_hint")
            new_field_req = st.checkbox("Required", value=True, key="new_field_req")

            remove_labels = st.multiselect(
                "Remove these fields",
                [f.label for f in current.intake_fields],
                key="remove_fields",
            )
            save_btn = st.form_submit_button("Save field changes")

        if save_btn:
            from industry_config import IntakeField
            updated_fields = [
                f for f in current.intake_fields if f.label not in remove_labels
            ]
            if new_field_label.strip():
                updated_fields.append(IntakeField(
                    id=f"custom_{new_field_label.lower().replace(' ', '_')}",
                    label=new_field_label.strip(),
                    kind=new_field_kind,
                    hint=new_field_hint.strip(),
                    required=new_field_req,
                ))
            merged = template_to_db_dict(current)
            merged["intake_fields"] = [
                {"id": f.id, "label": f.label, "kind": f.kind,
                 "options": f.options, "required": f.required, "hint": f.hint}
                for f in updated_fields
            ]
            updated_template = template_from_db_dict(merged)
            biz_row = conn.execute(
                "SELECT plan_source FROM business_config WHERE workspace_id=?",
                (workspace_id,),
            ).fetchone()
            ps = biz_row["plan_source"] if biz_row else "guided_template"
            save_business_config(conn, workspace_id, updated_template,
                                  approved=False, plan_source=ps)
            st.success("Fields updated.")
            st.rerun()

    if not done:
        if st.button("Mark as reviewed", key=f"mark_{step_id}"):
            _mark_step(conn, workspace_id, step_id, completed_steps)
            st.rerun()


def _render_workflow_step(conn, workspace_id, step_id, done, completed_steps, template):
    biz = conn.execute(
        "SELECT config_json FROM business_config WHERE workspace_id=?", (workspace_id,)
    ).fetchone()
    current = template_from_db_dict(json.loads(biz["config_json"])) if biz else template

    st.write(
        f"Review the suggested steps for a **{current.display_name}** {current.job_noun}. "
        "Add or remove steps before approving."
    )

    for i, step in enumerate(current.workflow_steps, 1):
        st.write(f"{i}. **{step.action}** — *{step.role}*")
        if step.detail:
            st.caption(f"   {step.detail}")

    with st.expander("✏️ Customise workflow steps"):
        with st.form(f"edit_steps_{step_id}"):
            new_action = st.text_input("Add a new step — action", key="new_step_action")
            new_role = st.text_input("Role responsible", key="new_step_role",
                                      placeholder=f"e.g. {current.workflow_steps[0].role if current.workflow_steps else 'Technician'}")
            new_detail = st.text_input("Detail (optional)", key="new_step_detail")

            remove_actions = st.multiselect(
                "Remove these steps",
                [s.action for s in current.workflow_steps],
                key="remove_steps",
            )
            save_btn = st.form_submit_button("Save step changes")

        if save_btn:
            from industry_config import WorkflowStep
            updated_steps = [
                s for s in current.workflow_steps if s.action not in remove_actions
            ]
            if new_action.strip():
                updated_steps.append(WorkflowStep(
                    id=f"custom_{new_action.lower().replace(' ', '_')[:30]}",
                    action=new_action.strip(),
                    role=new_role.strip() or "Team member",
                    detail=new_detail.strip(),
                ))
            merged = template_to_db_dict(current)
            merged["workflow_steps"] = [
                {"id": s.id, "action": s.action, "role": s.role, "detail": s.detail}
                for s in updated_steps
            ]
            updated_template = template_from_db_dict(merged)
            biz_row = conn.execute(
                "SELECT plan_source FROM business_config WHERE workspace_id=?",
                (workspace_id,),
            ).fetchone()
            ps = biz_row["plan_source"] if biz_row else "guided_template"
            save_business_config(conn, workspace_id, updated_template,
                                  approved=False, plan_source=ps)
            st.success("Workflow steps updated.")
            st.rerun()

    if not done:
        if st.button("Mark as reviewed", key=f"mark_{step_id}"):
            _mark_step(conn, workspace_id, step_id, completed_steps)
            st.rerun()


def _render_first_client_form(
    conn, workspace_id, step_id, done, completed_steps, setup, template
):
    clients = conn.execute(
        "SELECT * FROM customers WHERE workspace_id=?", (workspace_id,)
    ).fetchall()
    if clients and done:
        st.write(f"{template.client_label.capitalize()} saved: {clients[0]['name']}")
        return

    client_label = template.client_label.capitalize()
    site_label = template.site_label
    symptom_label = template.symptom_label

    st.write(f"Register the first {client_label.lower()} and {site_label}.")
    with st.form("first_client_form"):
        cust_name = st.text_input(f"{client_label} name")
        address = st.text_input(f"Service address")
        site_name = st.text_input(f"{site_label.capitalize()} name (optional)")
        # Industry-specific extra field
        if template.industry_id == "appliance_repair":
            extra_label = "Appliance type"
            extra_val = st.selectbox(
                extra_label,
                ["Washer", "Dryer", "Dishwasher", "Refrigerator",
                 "Oven/Range", "Microwave", "Other"],
            )
        elif template.industry_id == "landscaping":
            extra_label = "Service type"
            extra_val = st.selectbox(
                extra_label,
                ["Weekly lawn mowing", "Spring/fall clean-up",
                 "Hedge trimming", "Tree work", "Landscaping project", "Other"],
            )
        elif template.industry_id == "commercial_cleaning":
            extra_label = "Building type"
            extra_val = st.selectbox(
                extra_label,
                ["Office", "Retail", "Medical/Dental", "Industrial",
                 "School/Institution", "Restaurant", "Other"],
            )
        else:
            extra_label = symptom_label.capitalize()
            extra_val = st.text_input(extra_label)

        symptom_or_scope = st.text_area(
            symptom_label.capitalize(),
            placeholder=f"e.g. {template.setup_plan_notes[:60]}",
        )
        submitted = st.form_submit_button(f"Save {client_label.lower()}")

    if submitted and cust_name and address:
        cust_id = f"C-NEW-{uuid.uuid4().hex[:6].upper()}"
        site_id = f"S-NEW-{uuid.uuid4().hex[:6].upper()}"
        conn.execute(
            "INSERT INTO customers(id,workspace_id,name) VALUES(?,?,?)",
            (cust_id, workspace_id, cust_name),
        )
        conn.execute(
            "INSERT INTO sites(id,workspace_id,customer_id,name,service_address) "
            "VALUES(?,?,?,?,?)",
            (site_id, workspace_id, cust_id, site_name or cust_name, address),
        )
        # For appliance repair: also save the appliance record
        if template.industry_id == "appliance_repair":
            ap_id = f"AP-NEW-{uuid.uuid4().hex[:6].upper()}"
            conn.execute(
                "INSERT INTO appliances(id,workspace_id,site_id,type,location,model) "
                "VALUES(?,?,?,?,?,?)",
                (ap_id, workspace_id, site_id, extra_val, "", None),
            )
        # For other industries: save a source note with the extra info
        else:
            note_id = f"NOTE-{uuid.uuid4().hex[:6].upper()}"
            note_text = f"{extra_label}: {extra_val}"
            if symptom_or_scope.strip():
                note_text += f"\n{symptom_label.capitalize()}: {symptom_or_scope.strip()}"
            conn.execute(
                "INSERT INTO source_notes(id,workspace_id,site_id,author_role,text) "
                "VALUES(?,?,?,'Founder setup',?)",
                (note_id, workspace_id, site_id, note_text),
            )
        conn.commit()
        _mark_step(conn, workspace_id, step_id, completed_steps)
        st.success(
            f"Saved {client_label.lower()} {cust_name} · "
            f"{extra_label}: {extra_val}."
        )
        st.rerun()
    elif submitted:
        st.warning(f"Enter at least a {client_label.lower()} name and address.")


def _render_roles_form(conn, workspace_id, step_id, done, completed_steps, setup):
    if done:
        st.write(f"Handoff: {setup['handoff']}")
        return
    with st.form("roles_form"):
        handoff = st.text_area(
            "Who confirms bookings, carries out the work and owns follow-ups?",
            value=setup["handoff"] or "",
        )
        submitted = st.form_submit_button("Save and mark complete")
    if submitted:
        conn.execute(
            "UPDATE founder_setup SET handoff=?, updated_at=datetime('now') "
            "WHERE workspace_id=?",
            (handoff, workspace_id),
        )
        conn.commit()
        _mark_step(conn, workspace_id, step_id, completed_steps)
        st.rerun()


def _render_agents_step(conn, workspace_id, step_id, done, completed_steps, template):
    """Show industry-appropriate agent recommendations."""
    biz = conn.execute(
        "SELECT config_json FROM business_config WHERE workspace_id=?", (workspace_id,)
    ).fetchone()
    current = template_from_db_dict(json.loads(biz["config_json"])) if biz else template

    st.write(
        f"These AI agents are suggested for a **{current.display_name}** business. "
        "Core agents address the main operations; optional agents add efficiency; "
        "not-applicable agents are hidden by default."
    )

    has_core = False
    for agent in current.agents:
        if agent.relevance == "not_applicable":
            continue
        badge = "🔵 Core" if agent.relevance == "core" else "⚪ Optional"
        st.write(f"**{badge} · {agent.name}** (`{agent.scope}`)")
        st.caption(f"  {agent.reason}")
        has_core = True

    if not has_core:
        st.info("No agents are currently recommended for this industry template.")

    # Show what is NOT recommended
    not_applicable = [a for a in current.agents if a.relevance == "not_applicable"]
    if not_applicable:
        with st.expander("Not applicable for this industry"):
            for agent in not_applicable:
                st.write(f"~~{agent.name}~~ — {agent.reason}")

    if not done:
        if st.button("Mark as reviewed", key=f"mark_{step_id}"):
            _mark_step(conn, workspace_id, step_id, completed_steps)
            st.rerun()


# ---------------------------------------------------------------------------
# Shared display helpers
# ---------------------------------------------------------------------------

def _render_saved_clients(conn, workspace_id, template):
    customers = conn.execute(
        "SELECT * FROM customers WHERE workspace_id=? ORDER BY name",
        (workspace_id,),
    ).fetchall()
    if not customers:
        return

    client_label = template.client_label.capitalize() + "s"
    st.subheader(f"Saved {client_label}")
    for cust in customers:
        sites = conn.execute(
            "SELECT * FROM sites WHERE customer_id=? AND workspace_id=?",
            (cust["id"], workspace_id),
        ).fetchall()
        st.write(f"**{cust['name']}** (`{cust['id']}`)")
        for site in sites:
            st.write(f"  📍 {site['service_address']}")
            # For appliance repair show appliances; for others show source notes
            if template.industry_id == "appliance_repair":
                appliances = conn.execute(
                    "SELECT * FROM appliances WHERE site_id=? AND workspace_id=?",
                    (site["id"], workspace_id),
                ).fetchall()
                for ap in appliances:
                    model_txt = ap["model"] or "unknown model"
                    st.write(f"  &nbsp;&nbsp;— {ap['type']} ({ap['location'] or '—'}) · {model_txt}")
            else:
                notes = conn.execute(
                    "SELECT text FROM source_notes WHERE site_id=? AND workspace_id=? "
                    "AND author_role='Founder setup'",
                    (site["id"], workspace_id),
                ).fetchall()
                for note in notes:
                    st.write(f"  &nbsp;&nbsp;— {note['text'][:80]}")


def _mark_step(conn, workspace_id, step_id, completed_steps):
    if step_id not in completed_steps:
        completed_steps = list(completed_steps) + [step_id]
    conn.execute(
        "UPDATE founder_setup SET completed_steps=?, updated_at=datetime('now') "
        "WHERE workspace_id=?",
        (json.dumps(completed_steps), workspace_id),
    )
    conn.commit()
