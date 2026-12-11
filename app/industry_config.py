"""Industry configuration templates.

This module is the single source of truth for industry-specific defaults.
It has NO Streamlit dependency and NO database dependency — pure data.

Each template describes:
  - intake_fields:   ordered list of fields collected at first contact
  - workflow_steps:  default service-visit steps
  - agents:          recommended AI agents, with a flag for whether they apply
  - client_label:    what to call the people being served (customer/client/tenant)
  - site_label:      what to call the service location
  - job_noun:        singular noun for a unit of work (visit/job/service)
  - request_noun:    what a customer submits (request/call/enquiry)
  - symptom_label:   what the problem field is called (symptom/complaint/scope)

Adding a new industry: add an entry to INDUSTRY_TEMPLATES with the same schema.
No other file needs to change for a new industry to appear in the initial form.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class IntakeField:
    id: str
    label: str
    kind: str          # text | select | textarea | number | checkbox
    options: list[str] = field(default_factory=list)
    required: bool = True
    hint: str = ""


@dataclass
class WorkflowStep:
    id: str
    action: str
    role: str          # e.g. "Intake coordinator", "Technician", "Crew lead"
    detail: str = ""


@dataclass
class AgentRecommendation:
    id: str
    name: str
    scope: str
    relevance: str     # "core" | "optional" | "not_applicable"
    reason: str = ""


@dataclass
class IndustryTemplate:
    industry_id: str
    display_name: str
    client_label: str    # "customer", "client", "resident"
    site_label: str      # "property", "site", "location"
    job_noun: str        # "visit", "job", "service"
    request_noun: str    # "request", "call", "enquiry"
    symptom_label: str   # "symptom", "complaint", "scope of work"
    intake_fields: list[IntakeField] = field(default_factory=list)
    workflow_steps: list[WorkflowStep] = field(default_factory=list)
    agents: list[AgentRecommendation] = field(default_factory=list)
    setup_plan_notes: str = ""


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

APPLIANCE_REPAIR = IndustryTemplate(
    industry_id="appliance_repair",
    display_name="Appliance repair",
    client_label="customer",
    site_label="property",
    job_noun="visit",
    request_noun="request",
    symptom_label="reported symptom",
    setup_plan_notes=(
        "Record the appliance type, its location in the home, and the model number. "
        "Collect the reported symptom on every first call."
    ),
    intake_fields=[
        IntakeField("customer_name",    "Customer name",           "text"),
        IntakeField("service_address",  "Service address",         "text"),
        IntakeField("appliance_type",   "Appliance type",          "select",
                    options=["Washer", "Dryer", "Dishwasher", "Refrigerator",
                             "Oven/Range", "Microwave", "Freezer", "Other"]),
        IntakeField("appliance_location", "Location in home",      "text",    required=False,
                    hint="e.g. Basement, Upstairs, Kitchen"),
        IntakeField("model_number",     "Model number",            "text",    required=False,
                    hint="Leave blank if unknown — a photo follow-up will be created"),
        IntakeField("reported_symptom", "Reported symptom",        "textarea",
                    hint="e.g. Washer will not drain"),
        IntakeField("earliest_access",  "Earliest access time",    "text",    required=False,
                    hint="e.g. 14:00 or 'after 2 p.m.'"),
    ],
    workflow_steps=[
        WorkflowStep("confirm_booking",  "Confirm appointment with customer", "Intake coordinator",
                     "Verify address, appliance, symptom and arrival window."),
        WorkflowStep("arrive_diagnose",  "Arrive and diagnose",               "Technician",
                     "Inspect the appliance. Record findings in the field note."),
        WorkflowStep("repair_or_quote",  "Repair or quote parts",             "Technician",
                     "Complete repair if parts are on hand; otherwise provide a quote."),
        WorkflowStep("record_outcome",   "Record outcome and materials used",  "Technician",
                     "List materials consumed and the final outcome."),
        WorkflowStep("collect_payment",  "Collect payment",                   "Technician",
                     "Issue receipt and log the payment."),
        WorkflowStep("log_follow_ups",   "Log any outstanding follow-ups",    "Technician",
                     "Open follow-up tasks for missing model photos or return visits."),
    ],
    agents=[
        AgentRecommendation("agent_intake",    "Repair Intake Agent",
                            "intake",   "core",
                            "Extracts symptom, appliance and access time from inbound messages."),
        AgentRecommendation("agent_regional",  "Regional Equipment Model Agent",
                            "equipment lookup", "core",
                            "Looks up verified appliance models by area from your service history."),
        AgentRecommendation("agent_scheduler", "Appointment Scheduling Agent",
                            "calendar", "optional",
                            "Finds the next available slot given shift and travel constraints."),
    ],
)


LANDSCAPING = IndustryTemplate(
    industry_id="landscaping",
    display_name="Landscaping",
    client_label="client",
    site_label="property",
    job_noun="job",
    request_noun="enquiry",
    symptom_label="scope of work",
    setup_plan_notes=(
        "Record the property size and the services requested. "
        "Note any access restrictions, gates or parking instructions."
    ),
    intake_fields=[
        IntakeField("client_name",       "Client name",             "text"),
        IntakeField("service_address",   "Service address",         "text"),
        IntakeField("property_size",     "Approximate property size","text",   required=False,
                    hint="e.g. Standard residential lot, Large corner lot"),
        IntakeField("services_requested","Services requested",       "textarea",
                    hint="e.g. Weekly lawn mowing, Spring clean-up, Hedge trimming"),
        IntakeField("access_notes",      "Access notes",            "text",   required=False,
                    hint="e.g. Gate code 1234, Park on street"),
        IntakeField("earliest_access",   "Earliest start time",     "text",   required=False,
                    hint="e.g. 08:00 or 'after 9 a.m.'"),
        IntakeField("frequency",         "Service frequency",        "select", required=False,
                    options=["One-time", "Weekly", "Bi-weekly", "Monthly", "Seasonal"]),
    ],
    workflow_steps=[
        WorkflowStep("confirm_booking",  "Confirm booking with client",        "Coordinator",
                     "Confirm address, service scope, start time and crew assignment."),
        WorkflowStep("arrive_assess",    "Arrive and assess the property",     "Crew lead",
                     "Walk the property, note any hazards or special conditions."),
        WorkflowStep("complete_service", "Complete the service",               "Crew",
                     "Carry out all requested tasks. Record anything unusual."),
        WorkflowStep("record_outcome",   "Record work done and materials used", "Crew lead",
                     "Log time, materials (mulch, seed, fertiliser) and observations."),
        WorkflowStep("collect_payment",  "Collect payment or send invoice",    "Coordinator",
                     "Issue receipt or invoice and log the payment."),
        WorkflowStep("log_follow_ups",   "Log follow-up tasks",               "Crew lead",
                     "Note return visits, overgrown areas, or client requests for next time."),
    ],
    agents=[
        AgentRecommendation("agent_intake",    "Service Request Agent",
                            "intake",   "core",
                            "Extracts service scope, property address and scheduling preferences from client messages."),
        AgentRecommendation("agent_regional",  "Regional Equipment Model Agent",
                            "equipment lookup", "not_applicable",
                            "Not applicable for landscaping — your equipment is managed by your team, not per client property."),
        AgentRecommendation("agent_scheduler", "Appointment Scheduling Agent",
                            "calendar", "optional",
                            "Matches crew availability to client requests and travel time."),
        AgentRecommendation("agent_route",     "Route Optimisation Agent",
                            "routing",  "optional",
                            "Orders daily jobs by location to minimise drive time."),
    ],
)


COMMERCIAL_CLEANING = IndustryTemplate(
    industry_id="commercial_cleaning",
    display_name="Commercial cleaning",
    client_label="client",
    site_label="location",
    job_noun="service",
    request_noun="request",
    symptom_label="cleaning scope",
    setup_plan_notes=(
        "Record the building type and total square footage. "
        "Note which areas are in scope and any access or security requirements."
    ),
    intake_fields=[
        IntakeField("client_name",       "Client / business name",  "text"),
        IntakeField("service_address",   "Service address",         "text"),
        IntakeField("building_type",     "Building type",           "select",
                    options=["Office", "Retail", "Medical/Dental", "Industrial",
                             "School/Institution", "Restaurant", "Other"]),
        IntakeField("area_sqft",         "Area (sq ft, approx.)",   "number", required=False),
        IntakeField("cleaning_scope",    "Cleaning scope",          "textarea",
                    hint="e.g. Full office clean, Washrooms only, Post-construction deep clean"),
        IntakeField("access_instructions","Access / security notes", "text",   required=False,
                    hint="e.g. Key box code, After-hours entry, Security sign-in"),
        IntakeField("earliest_access",   "Earliest start time",     "text",   required=False,
                    hint="e.g. 18:00 for after-hours"),
        IntakeField("frequency",         "Service frequency",        "select", required=False,
                    options=["One-time", "Daily", "Weekly", "Bi-weekly", "Monthly"]),
    ],
    workflow_steps=[
        WorkflowStep("confirm_booking",  "Confirm booking with client",           "Coordinator",
                     "Confirm address, scope, start time, access details and crew assignment."),
        WorkflowStep("arrive_check_in",  "Arrive and check in",                   "Crew lead",
                     "Sign in if required. Confirm the scope of work for this visit."),
        WorkflowStep("complete_service", "Complete the cleaning service",          "Crew",
                     "Work through all areas in scope. Flag any damage or hazards found."),
        WorkflowStep("quality_check",    "Quality check before leaving",          "Crew lead",
                     "Walk through completed areas. Confirm all tasks are done."),
        WorkflowStep("collect_payment",  "Collect payment or submit invoice",     "Coordinator",
                     "Issue receipt or invoice and log the payment."),
        WorkflowStep("log_follow_ups",   "Log follow-up tasks",                  "Crew lead",
                     "Note areas needing extra attention next visit or client feedback."),
    ],
    agents=[
        AgentRecommendation("agent_intake",    "Service Request Agent",
                            "intake",   "core",
                            "Extracts cleaning scope, address and scheduling preferences from client messages."),
        AgentRecommendation("agent_regional",  "Regional Equipment Model Agent",
                            "equipment lookup", "not_applicable",
                            "Not applicable for commercial cleaning — equipment is not tracked per client location."),
        AgentRecommendation("agent_scheduler", "Appointment Scheduling Agent",
                            "calendar", "optional",
                            "Matches crew availability to client bookings."),
        AgentRecommendation("agent_route",     "Route Optimisation Agent",
                            "routing",  "optional",
                            "Orders daily jobs by location to minimise drive time."),
    ],
)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

INDUSTRY_TEMPLATES: dict[str, IndustryTemplate] = {
    t.industry_id: t
    for t in [APPLIANCE_REPAIR, LANDSCAPING, COMMERCIAL_CLEANING]
}

INDUSTRY_DISPLAY_NAMES: dict[str, str] = {
    k: v.display_name for k, v in INDUSTRY_TEMPLATES.items()
}


def detect_industry(service_description: str) -> str:
    """
    Return the best-matching industry_id from the description text.
    Uses simple keyword matching — no model required.
    Returns "appliance_repair" as the default when nothing matches.
    """
    lower = service_description.lower()
    scores: dict[str, int] = {k: 0 for k in INDUSTRY_TEMPLATES}

    rules: list[tuple[str, list[str]]] = [
        ("appliance_repair", [
            "applian", "repair", "wash", "dryer", "dishwasher",
            "fridge", "refrigerator", "oven", "microwave",
        ]),
        ("landscaping", [
            "landscap", "lawn", "mow", "garden", "hedge", "tree",
            "shrub", "mulch", "grass", "outdoor", "yard",
        ]),
        ("commercial_cleaning", [
            "clean", "janitorial", "sanit", "office clean",
            "commercial clean", "maid", "housekeep",
        ]),
    ]
    for industry_id, keywords in rules:
        for kw in keywords:
            if kw in lower:
                scores[industry_id] += 1

    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        return "appliance_repair"
    return best


def get_template(industry_id: str) -> IndustryTemplate:
    """Return the template for industry_id, falling back to appliance_repair."""
    return INDUSTRY_TEMPLATES.get(industry_id, APPLIANCE_REPAIR)


def template_to_db_dict(template: IndustryTemplate) -> dict[str, Any]:
    """
    Serialise a template to a dict suitable for JSON storage in business_config.
    Only the mutable parts are stored (fields, steps, agents).
    The industry_id is stored separately as the lookup key.
    """
    return {
        "industry_id": template.industry_id,
        "display_name": template.display_name,
        "client_label": template.client_label,
        "site_label": template.site_label,
        "job_noun": template.job_noun,
        "request_noun": template.request_noun,
        "symptom_label": template.symptom_label,
        "intake_fields": [
            {
                "id": f.id, "label": f.label, "kind": f.kind,
                "options": f.options, "required": f.required, "hint": f.hint,
            }
            for f in template.intake_fields
        ],
        "workflow_steps": [
            {"id": s.id, "action": s.action, "role": s.role, "detail": s.detail}
            for s in template.workflow_steps
        ],
        "agents": [
            {
                "id": a.id, "name": a.name, "scope": a.scope,
                "relevance": a.relevance, "reason": a.reason,
            }
            for a in template.agents
        ],
        "setup_plan_notes": template.setup_plan_notes,
    }


def template_from_db_dict(d: dict[str, Any]) -> IndustryTemplate:
    """Deserialise a business_config JSON blob back into an IndustryTemplate."""
    return IndustryTemplate(
        industry_id=d.get("industry_id", "appliance_repair"),
        display_name=d.get("display_name", ""),
        client_label=d.get("client_label", "customer"),
        site_label=d.get("site_label", "property"),
        job_noun=d.get("job_noun", "visit"),
        request_noun=d.get("request_noun", "request"),
        symptom_label=d.get("symptom_label", "reported symptom"),
        setup_plan_notes=d.get("setup_plan_notes", ""),
        intake_fields=[
            IntakeField(
                id=f["id"], label=f["label"], kind=f["kind"],
                options=f.get("options", []), required=f.get("required", True),
                hint=f.get("hint", ""),
            )
            for f in d.get("intake_fields", [])
        ],
        workflow_steps=[
            WorkflowStep(
                id=s["id"], action=s["action"], role=s["role"],
                detail=s.get("detail", ""),
            )
            for s in d.get("workflow_steps", [])
        ],
        agents=[
            AgentRecommendation(
                id=a["id"], name=a["name"], scope=a["scope"],
                relevance=a.get("relevance", "optional"),
                reason=a.get("reason", ""),
            )
            for a in d.get("agents", [])
        ],
    )
