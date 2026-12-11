"""Shared founder configuration, planning and optional model support."""

from __future__ import annotations

import json
import os
from urllib import parse, request as urlrequest

from industry_config import (
    IndustryTemplate, get_template, template_from_db_dict, template_to_db_dict,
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
    commit: bool = True,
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
    if commit:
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
