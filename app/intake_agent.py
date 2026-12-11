"""Repair Intake Agent module."""

import hashlib
import json
import os
import re
import uuid
from urllib import parse, request as urlrequest

import streamlit as st
from pydantic import BaseModel, Field, ValidationError


INBOX_JSON = __import__("pathlib").Path(__file__).parent.parent / "bob-starter" / "inbox.json"

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class ModelExtractionResult(BaseModel):
    """Validated output from the LLM extraction call."""
    symptom: str = Field(default="", description="Concise symptom description, 10 words or fewer")
    missing_info: list[str] = Field(
        default_factory=list,
        description="Items still needed: which_appliance | model_photo | access_time | service_date",
    )
    appliance_type: str = Field(default="", description="Normalised appliance type mentioned, e.g. Washer")
    appliance_location: str = Field(default="", description="Floor or room if mentioned, e.g. Upstairs")
    earliest_access: str | None = Field(
        default=None, description="HH:MM 24-hour if extractable, else null"
    )
    requested_date: str | None = Field(
        default=None, description="YYYY-MM-DD if a service date is mentioned, else null"
    )
    site_name_hint: str = Field(
        default="", description="Property name or address fragment mentioned in the message"
    )


class IntakeDraft(BaseModel):
    work_order_id: str = Field(default="")
    site_id: str = Field(default="")
    appliance_id: str | None = Field(default=None)
    reported_symptom: str = Field(default="")
    earliest_access: str | None = Field(default=None)
    requested_date: str | None = Field(default=None)
    model_photo_pending: bool = Field(default=False)
    missing_info: list[str] = Field(default_factory=list)
    suggested_question: str = Field(default="")
    ai_generated: bool = Field(default=False)
    cited_source_ids: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def render(conn, workspace_id, message_id=None):
    st.header("Repair Intake Agent")

    with open(INBOX_JSON, encoding="utf-8") as f:
        inbox_data = json.load(f)
    messages = inbox_data["messages"]
    calls = inbox_data.get("call_examples", [])

    channels = ["SMS message"] + (["Simulated call CALL-101"] if calls else []) + ["Paste a note"]
    channel_choice = st.selectbox("Input channel", channels)

    if channel_choice == "Paste a note":
        pasted = st.text_area("Paste the customer's note or service request here:")
        if pasted:
            # Fix #7: pin source_id to a stable hash of the input text so reruns
            # do not generate a new UUID and lose session state.
            text_hash = hashlib.sha1(pasted.encode()).hexdigest()[:10].upper()
            _run_intake(conn, workspace_id, {
                "source_id": f"NOTE-{text_hash}",
                "channel": "Pasted note",
                "text": pasted,
                "site_id": None,
                "customer_id": None,
            })
        return

    if channel_choice.startswith("Simulated call"):
        call = calls[0] if calls else None
        if call:
            st.info(f"**{call['channel']}** · {call['scenario']}")
            show_transcript = st.checkbox("Show call transcript", value=False)
            if show_transcript:
                st.write("**Transcript:**")
                for turn in call["turns"]:
                    st.write(f"**{turn['speaker']}:** {turn['text']}")
                _run_intake(conn, workspace_id, {
                    "source_id": call["source_id"],
                    "channel": "Simulated call",
                    "text": " ".join(t["text"] for t in call["turns"]),
                    "site_id": call.get("site_id"),
                    "customer_id": call.get("customer_id"),
                    "related_request_id": call.get("related_request_id"),
                })
            else:
                st.caption("Enable the transcript to see speaker turns. You can also enter notes manually.")
                note = st.text_area("Enter notes from the call:")
                if note:
                    _run_intake(conn, workspace_id, {
                        "source_id": call["source_id"],
                        "channel": "Simulated call",
                        "text": note,
                        "site_id": call.get("site_id"),
                        "customer_id": call.get("customer_id"),
                        "related_request_id": call.get("related_request_id"),
                    })
        return

    # SMS
    pending = [m for m in messages if m["status"] == "awaiting_review"]
    if not pending:
        st.info("No pending messages.")
        return

    msg_ids = [m["source_id"] for m in pending]
    if message_id and message_id in msg_ids:
        selected_id = message_id
    else:
        selected_id = st.selectbox("Select message", msg_ids)

    msg = next(m for m in pending if m["source_id"] == selected_id)
    _run_intake(conn, workspace_id, {
        "source_id": msg["source_id"],
        "channel": msg["channel"],
        "text": msg["text"],
        "site_id": msg.get("site_id"),
        "customer_id": msg.get("customer_id"),
        "received_at": msg.get("received_at"),
    })


# ---------------------------------------------------------------------------
# Core intake flow
# ---------------------------------------------------------------------------

def _run_intake(conn, workspace_id, msg_info):
    source_id = msg_info["source_id"]

    # Fix #1: resolve site from message text if not supplied by the inbox record
    site_id = msg_info.get("site_id") or _resolve_site_from_text(
        conn, workspace_id, msg_info["text"]
    )

    st.divider()
    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("Original message")
        st.info(msg_info["text"])
        st.caption(f"Source: `{source_id}` · Channel: {msg_info['channel']}")

    # Retrieve relevant records
    appliances = []
    site = None
    if site_id:
        site = conn.execute(
            "SELECT * FROM sites WHERE id=? AND workspace_id=?",
            (site_id, workspace_id),
        ).fetchone()
        appliances = conn.execute(
            "SELECT * FROM appliances WHERE site_id=? AND workspace_id=?",
            (site_id, workspace_id),
        ).fetchall()

    # Service notes for site
    notes = []
    if site_id:
        notes = conn.execute(
            "SELECT sn.* FROM source_notes sn WHERE sn.workspace_id=? "
            "AND (sn.site_id=? OR sn.work_order_id IN "
            "(SELECT id FROM work_orders WHERE site_id=? AND workspace_id=?))",
            (workspace_id, site_id, site_id, workspace_id),
        ).fetchall()

    # Approved knowledge entries
    kb = conn.execute(
        "SELECT * FROM knowledge_entries WHERE workspace_id=? AND status='approved'",
        (workspace_id,),
    ).fetchall()

    with col2:
        st.subheader("Retrieved records")
        if site:
            st.write(f"**Property:** {site['name']} — {site['service_address']}")
        elif site_id is None:
            st.warning("Property not identified. Enter address or property name in the message.")
        if appliances:
            for ap in appliances:
                model_txt = (
                    f"Model: **{ap['model']}**"
                    if ap["model"]
                    else "Model: **unknown** (photo pending)"
                )
                st.write(f"- {ap['type']} ({ap['location']}) · {model_txt} `{ap['id']}`")
        if kb:
            st.write("**Intake guidance:**")
            for entry in kb:
                st.write(f"📋 {entry['text']}")
                st.caption(
                    f"Source: `{entry['source_id']}` · "
                    f"Approved by `{entry['approved_by_technician_id']}`"
                )

    st.divider()

    # Bug-A fix: use "intake_state_" prefix to avoid colliding with the
    # "intake_<source_id>" button key rendered by dashboard._render_incoming.
    state_key = f"intake_state_{source_id}"
    if state_key not in st.session_state:
        st.session_state[state_key] = {
            "clarification_entered": False,
            "clarification_text": "",
            "draft": None,
        }
    state = st.session_state[state_key]

    # Check for existing confirmed order (idempotency)
    existing_order = conn.execute(
        "SELECT * FROM work_orders WHERE workspace_id=? AND source_message_id=?",
        (workspace_id, source_id),
    ).fetchone()
    if existing_order:
        st.success(
            f"✅ Order already confirmed: `{existing_order['id']}` · {existing_order['status']}"
        )
        _show_order_details(conn, workspace_id, existing_order)
        return

    # Build draft once and persist it in session state
    if state["draft"] is None:
        draft = _build_draft(
            conn, workspace_id, msg_info, site_id, appliances, notes, kb
        )
        state["draft"] = draft

    draft: IntakeDraft = state["draft"]

    st.subheader("Draft work order")
    _show_draft(draft, appliances)

    # Clarification round — only shown when essential info is still missing
    if draft.missing_info and not state["clarification_entered"]:
        st.warning(f"**Suggested question for homeowner:** {draft.suggested_question}")
        with st.form(f"clarify_{source_id}"):
            clarification = st.text_area(
                "Enter the homeowner's reply:",
                placeholder=(
                    "e.g. It's the upstairs washer. I'm home from 3 p.m. today."
                ),
            )
            submitted = st.form_submit_button("Update draft")
        if submitted and clarification:
            updated = _apply_clarification(
                conn, workspace_id, draft, clarification, appliances, notes
            )
            state["draft"] = updated
            state["clarification_entered"] = True
            state["clarification_text"] = clarification
            st.rerun()
    elif state["clarification_entered"]:
        st.success(f"Clarification applied: *{state['clarification_text']}*")

    # Confirmation form
    st.divider()
    st.subheader("Confirm and hand off")

    # Fix #8: determine whether essential fields are resolved before showing confirm
    unresolved = [f for f in state["draft"].missing_info if f == "which_appliance"]

    with st.form(f"confirm_{source_id}"):
        symptom = st.text_input(
            "Reported symptom", value=state["draft"].reported_symptom
        )
        access = st.text_input(
            "Earliest access time (HH:MM)",
            value=state["draft"].earliest_access or "",
        )
        req_date = st.text_input(
            "Requested service date (YYYY-MM-DD, leave blank for today)",
            value=state["draft"].requested_date or "",
        )

        # Appliance selection
        _PLACEHOLDER = "Select an appliance..."
        ap_options = {
            f"{ap['type']} ({ap['location']}) {ap['id']}": ap["id"]
            for ap in appliances
        }
        selected_ap_id = None
        if ap_options:
            draft_ap = state["draft"].appliance_id
            if draft_ap and draft_ap in ap_options.values():
                # Draft resolved a specific appliance — pre-select it
                default_label = next(
                    k for k, v in ap_options.items() if v == draft_ap
                )
                all_labels = list(ap_options.keys())
                default_index = all_labels.index(default_label)
            else:
                # Draft has no appliance (unresolved) — show placeholder first
                all_labels = [_PLACEHOLDER] + list(ap_options.keys())
                default_index = 0
            selected_ap_label = st.selectbox(
                "Appliance",
                all_labels,
                index=default_index,
            )
            selected_ap_id = ap_options.get(selected_ap_label)  # None for placeholder
        else:
            st.warning("No appliances on record for this site.")

        # Disable confirm when appliance is still ambiguous OR placeholder is chosen
        confirm_disabled = bool(unresolved) or selected_ap_id is None
        if confirm_disabled:
            st.error(
                "⚠️ Appliance not yet identified — answer the clarification question "
                "above before confirming."
            )
            confirm_btn = st.form_submit_button(
                "✅ Confirm order", type="primary", disabled=True
            )
        else:
            confirm_btn = st.form_submit_button("✅ Confirm order", type="primary")

        reject_btn = st.form_submit_button("Draft only (do not confirm)")

    if confirm_btn and not confirm_disabled:
        order_id = _confirm_order(
            conn,
            workspace_id,
            msg_info,
            source_id,
            symptom,
            access,
            req_date,
            selected_ap_id,
            site_id,
            state["draft"],
        )
        if order_id:
            st.success(
                f"Order `{order_id}` confirmed and added to the unassigned queue."
            )
            st.rerun()

    if reject_btn:
        st.info("Draft saved. Order counts and follow-ups are unchanged.")


# ---------------------------------------------------------------------------
# Fix #1 — resolve site from free-text
# ---------------------------------------------------------------------------

def _resolve_site_from_text(conn, workspace_id, text: str) -> str | None:
    """
    Try to match a known site by scanning the message for the property name or
    address fragments.  Returns a site_id or None.
    """
    if not text:
        return None
    text_lower = text.lower()
    sites = conn.execute(
        "SELECT * FROM sites WHERE workspace_id=?", (workspace_id,)
    ).fetchall()
    for site in sites:
        # Match on property name (e.g. "Cedar Duplex")
        if site["name"].lower() in text_lower:
            return site["id"]
        # Match on key address fragment: house number + first street word
        addr_tokens = site["service_address"].lower().split()
        if len(addr_tokens) >= 2:
            fragment = addr_tokens[0] + " " + addr_tokens[1]
            if fragment in text_lower:
                return site["id"]
    return None


# ---------------------------------------------------------------------------
# Fix #3, #4, #5 — build draft
# ---------------------------------------------------------------------------

# Symptom keyword mapping: each entry is (keywords_in_message, short_label).
# Multiple matching groups are COMBINED so that "loud noise during the spin cycle"
# produces "Appliance makes a loud noise during the spin cycle." rather than
# stopping at the first match.
_SYMPTOM_PATTERNS: list[tuple[tuple[str, ...], str]] = [
    (("won't drain", "will not drain", "not draining", "no drain"), "will not drain"),
    (("loud noise", "making noise", "noisy", "noise during", "noise when", "banging", "rattling", "rattle"), "makes a loud noise"),
    (("spin cycle", "during the spin", "won't spin", "not spinning"), "during the spin cycle"),
    (("spinning",), "has a spinning problem"),
    (("leak", "leaking", "water on the floor", "water on floor"), "is leaking"),
    (("won't start", "will not start", "doesn't start", "not starting", "won't turn on", "not turning on"), "will not start"),
    (("stops mid", "stops before", "shuts off", "turning off"), "stops before the cycle ends"),
    (("vibrat", "shaking", "moving across"), "is vibrating excessively"),
    (("burning smell", "smoke", "burning"), "emits a burning smell"),
    (("lid won't open", "lid won't close", "door won't open", "door won't close"), "has a door/lid problem"),
    (("no heat", "not heating", "won't heat"), "is not producing heat"),
    (("overflow", "overfill"), "is overflowing"),
    (("display", "error code", "flashing"), "is showing an error or flashing display"),
]

_DATE_WORDS = {
    "today": 0,
    "tomorrow": 1,
    "day after tomorrow": 2,
    "monday": None, "tuesday": None, "wednesday": None,
    "thursday": None, "friday": None, "saturday": None, "sunday": None,
}


def _extract_symptom(text: str) -> str:
    """
    Return a concise symptom description from free text.

    Collects ALL matching pattern labels and combines them into one sentence so
    that "loud noise during the spin cycle" is not truncated to just one aspect.
    Falls back to the first problem-sounding sentence when no pattern fires.
    """
    lower = text.lower()
    matched_labels: list[str] = []
    for keywords, label in _SYMPTOM_PATTERNS:
        if any(kw in lower for kw in keywords):
            matched_labels.append(label)

    if matched_labels:
        if len(matched_labels) == 1:
            return f"Appliance {matched_labels[0]}."
        # Join up to three labels preserving the order they appear
        combined = " and ".join(matched_labels[:3])
        return f"Appliance {combined}."

    # Fallback: take the first sentence that contains a problem indicator
    problem_words = {
        "broken", "not working", "doesn't work", "won't", "will not",
        "issue", "problem", "repair", "fix", "service", "help",
    }
    for sentence in re.split(r"[.!?]", text):
        s = sentence.strip()
        if s and any(pw in s.lower() for pw in problem_words):
            return s[:100].strip().rstrip(",;") + ("." if s.endswith(".") else ".")

    # Last resort: first sentence only, never the whole text
    first_sentence = re.split(r"[.!?\n]", text.strip())[0].strip()
    if first_sentence:
        return first_sentence[:100].rstrip(",;") + "."
    return ""


def _extract_date_access(text: str, demo_date: str | None) -> tuple[str | None, str | None]:
    """
    Return (requested_date YYYY-MM-DD | None, earliest_access HH:MM | None).
    Parses relative words (today/tomorrow) relative to demo_date, plus
    explicit clock times (2 p.m., 14:00, etc.).
    """
    import datetime

    lower = text.lower()
    base = None
    if demo_date:
        try:
            base = datetime.date.fromisoformat(demo_date)
        except ValueError:
            pass
    today = base or datetime.date.today()

    requested_date: str | None = None

    if "day after tomorrow" in lower:
        requested_date = (today + datetime.timedelta(days=2)).isoformat()
    elif "tomorrow" in lower:
        requested_date = (today + datetime.timedelta(days=1)).isoformat()
    elif "today" in lower:
        requested_date = today.isoformat()
    else:
        # Look for explicit date patterns: Dec 15, December 15, 2026-12-15
        m = re.search(
            r"\b(\d{4}-\d{2}-\d{2})\b"
            r"|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})\b",
            lower,
        )
        if m:
            if m.group(1):
                requested_date = m.group(1)
            else:
                month_abbr = m.group(2)[:3]
                day = int(m.group(3))
                months = {
                    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
                    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
                }
                month = months.get(month_abbr)
                if month:
                    year = today.year
                    try:
                        d = datetime.date(year, month, day)
                        if d < today:
                            d = datetime.date(year + 1, month, day)
                        requested_date = d.isoformat()
                    except ValueError:
                        pass

    # Extract access time
    earliest_access: str | None = None
    # Match patterns: "2 p.m.", "2pm", "14:00", "after 2", "from 3 p.m."
    time_pattern = re.compile(
        r"(?:after|from|at|around|by)?\s*(\d{1,2})(?::(\d{2}))?"
        r"\s*([ap]\.?m\.?)?",
        re.IGNORECASE,
    )
    for m in time_pattern.finditer(lower):
        hour_str = m.group(1)
        minute_str = m.group(2) or "00"
        ampm = (m.group(3) or "").lower().replace(".", "")
        hour = int(hour_str)
        minute = int(minute_str)
        # Only consider reasonable clock hours (1–12 for am/pm, 0–23 for 24h)
        if hour > 23 or minute > 59:
            continue
        if ampm == "pm" and hour < 12:
            hour += 12
        elif ampm == "am" and hour == 12:
            hour = 0
        elif not ampm:
            # No am/pm: treat small hours (1–6) as pm for service context
            if 1 <= hour <= 6:
                hour += 12
        if 7 <= hour <= 21:  # Reasonable service window
            earliest_access = f"{hour:02d}:{minute:02d}"
            break

    return requested_date, earliest_access


def _suggested_clarification_question(appliances, ap_type_hint: str) -> str:
    """
    Build a clarification question that names the actual locations stored in
    the database rather than hardcoding upstairs/basement.
    """
    # Filter to relevant appliance type if hinted
    relevant = appliances
    if ap_type_hint:
        relevant = [
            ap for ap in appliances
            if ap_type_hint.lower() in ap["type"].lower()
        ] or appliances

    if not relevant:
        return "Which appliance needs service and when will someone be home?"

    locations = [ap["location"] for ap in relevant if ap["location"]]
    if len(locations) >= 2:
        opts = " or ".join(locations)
        return (
            f"Which {relevant[0]['type'].lower()} needs service — {opts}? "
            "And when will someone be home to let us in?"
        )
    if len(relevant) > 1:
        return (
            f"You have {len(relevant)} {relevant[0]['type'].lower()}s registered. "
            "Which one needs service and when can we visit?"
        )
    return "When will someone be home to let the technician in?"


def _build_draft(
    conn, workspace_id, msg_info, site_id, appliances, notes, kb
) -> IntakeDraft:
    text = msg_info["text"]

    # Fix #3: extract symptom without copying the whole message
    symptom = _extract_symptom(text)

    # Fix #4: extract date and access time
    ws_row = conn.execute(
        "SELECT demo_date FROM workspaces WHERE id=?", (workspace_id,)
    ).fetchone()
    demo_date = ws_row["demo_date"] if ws_row else None
    requested_date, earliest_access = _extract_date_access(text, demo_date)

    missing: list[str] = []

    # Guess the appliance type being mentioned
    ap_type_hint = _guess_appliance_type(text)

    # Fix #5: match appliance type to what's in the DB
    matching_appliances = (
        [ap for ap in appliances if ap_type_hint.lower() in ap["type"].lower()]
        if ap_type_hint
        else appliances
    )
    # Fall back to all appliances if type match yields nothing
    if not matching_appliances:
        matching_appliances = appliances

    ap_id: str | None = None

    if len(matching_appliances) > 1:
        missing.append("which_appliance")
    elif len(matching_appliances) == 1:
        ap_id = matching_appliances[0]["id"]
    elif not appliances:
        missing.append("which_appliance")

    # Fix #3b: only add access_time / service_date to missing_info if the
    # customer did NOT already supply them in the original message.
    # This prevents asking for information they have already provided.
    if earliest_access is None:
        missing.append("access_time")

    if requested_date is None:
        missing.append("service_date")

    # Check for unknown model on identified appliance
    model_photo_pending = False
    if ap_id:
        ap = next((a for a in appliances if a["id"] == ap_id), None)
        if ap and not ap["model"]:
            model_photo_pending = True
            missing.append("model_photo")

    # Build suggested clarification question from ONLY the still-missing items.
    # Only ask about which_appliance when that is genuinely unresolved.
    suggested_q = _suggested_clarification_question(matching_appliances, ap_type_hint)
    if "which_appliance" not in missing:
        # Appliance is identified — do not ask about it
        if "access_time" in missing:
            suggested_q = "When will someone be home to let the technician in?"
        else:
            suggested_q = ""

    cited = [n["id"] for n in notes[:3]]
    if kb:
        cited += [e["id"] for e in kb[:1]]

    # Attempt LLM extraction (Fix #9)
    ai_success = False
    model_url = os.getenv("INTAKE_MODEL_URL")
    model_name = os.getenv("INTAKE_MODEL_NAME")
    if model_url and model_name:
        try:
            extracted = _call_model(
                model_url, model_name, text, appliances, notes, kb, demo_date
            )
            ai_success = True
            if extracted.symptom:
                symptom = extracted.symptom
            if extracted.missing_info:
                missing = extracted.missing_info
            if extracted.earliest_access:
                earliest_access = extracted.earliest_access
            if extracted.requested_date:
                requested_date = extracted.requested_date
            # Refine appliance match from LLM location hint
            if extracted.appliance_location and "which_appliance" in missing:
                hint = extracted.appliance_location.lower()
                for ap in matching_appliances:
                    if hint in (ap["location"] or "").lower():
                        ap_id = ap["id"]
                        missing = [m for m in missing if m != "which_appliance"]
                        break
        except Exception as exc:
            # Silently fall back; model label stays "Manual entry"
            _ = exc

    # Fix #3c: do not preselect the appliance when its identity is unresolved.
    # ap_id stays None when which_appliance is in missing_info.
    if "which_appliance" in missing:
        ap_id = None

    return IntakeDraft(
        site_id=site_id or "",
        appliance_id=ap_id,
        reported_symptom=symptom,
        earliest_access=earliest_access,
        requested_date=requested_date,
        model_photo_pending=model_photo_pending,
        missing_info=missing,
        suggested_question=suggested_q,
        ai_generated=ai_success,
        cited_source_ids=cited,
    )


def _guess_appliance_type(text: str) -> str:
    """Return the most likely appliance type keyword from the message text."""
    lower = text.lower()
    types = [
        ("washer", "washing machine", "laundry machine"),
        ("dryer",),
        ("dishwasher",),
        ("refrigerator", "fridge"),
        ("oven", "stove", "range"),
        ("microwave",),
        ("freezer",),
    ]
    canonical = ["Washer", "Dryer", "Dishwasher", "Refrigerator", "Oven", "Microwave", "Freezer"]
    for i, synonyms in enumerate(types):
        if any(s in lower for s in synonyms):
            return canonical[i]
    return ""


# ---------------------------------------------------------------------------
# Fix #6 — apply clarification
# ---------------------------------------------------------------------------

def _apply_clarification(
    conn, workspace_id, draft: IntakeDraft, clarification: str, appliances, notes
) -> IntakeDraft:
    text = clarification
    lower = text.lower()
    ap_id = draft.appliance_id
    earliest_access = draft.earliest_access
    requested_date = draft.requested_date
    model_photo_pending = draft.model_photo_pending
    missing = list(draft.missing_info)

    # Fix #6: fuzzy floor/location matching — tokenise location and check for overlap
    if "which_appliance" in missing:
        for ap in appliances:
            loc = (ap["location"] or "").lower()
            # Split location into words and check each word appears in reply
            loc_tokens = set(re.split(r"\W+", loc)) - {"", "the", "a", "an"}
            if loc_tokens and loc_tokens.issubset(set(re.split(r"\W+", lower))):
                ap_id = ap["id"]
                missing = [m for m in missing if m != "which_appliance"]
                break
            # Also check direct substring (original behaviour)
            if loc and loc in lower:
                ap_id = ap["id"]
                missing = [m for m in missing if m != "which_appliance"]
                break

    # Fix #6: extract date and time from clarification reply too
    ws_row = conn.execute(
        "SELECT demo_date FROM workspaces WHERE id=?", (workspace_id,)
    ).fetchone()
    demo_date = ws_row["demo_date"] if ws_row else None
    new_date, new_access = _extract_date_access(text, demo_date)
    if new_date and not requested_date:
        requested_date = new_date
        missing = [m for m in missing if m != "service_date"]
    if new_access and not earliest_access:
        earliest_access = new_access
        missing = [m for m in missing if m != "access_time"]

    # Photo intent in clarification
    if "photo" in lower or "label" in lower or "picture" in lower:
        model_photo_pending = True

    # Re-check model for newly identified appliance
    if ap_id:
        ap = next((a for a in appliances if a["id"] == ap_id), None)
        if ap and not ap["model"]:
            model_photo_pending = True
            if "model_photo" not in missing:
                missing.append("model_photo")
        elif ap and ap["model"]:
            # Model known — no photo needed
            model_photo_pending = False
            missing = [m for m in missing if m != "model_photo"]

    # Rebuild suggested question for any remaining gaps
    unresolved = [m for m in missing if m == "which_appliance"]
    if unresolved:
        ap_type_hint = _guess_appliance_type(draft.reported_symptom)
        new_q = _suggested_clarification_question(appliances, ap_type_hint)
    else:
        new_q = ""

    return IntakeDraft(
        site_id=draft.site_id,
        appliance_id=ap_id,
        reported_symptom=draft.reported_symptom,
        earliest_access=earliest_access,
        requested_date=requested_date,
        model_photo_pending=model_photo_pending,
        missing_info=missing,
        suggested_question=new_q,
        ai_generated=draft.ai_generated,
        cited_source_ids=draft.cited_source_ids,
    )


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def _show_draft(draft: IntakeDraft, appliances):
    ap = None
    if draft.appliance_id and appliances:
        ap = next((a for a in appliances if a["id"] == draft.appliance_id), None)

    col1, col2 = st.columns(2)
    with col1:
        st.write(
            f"**Appliance:** "
            f"{ap['type'] + ' (' + ap['location'] + ')' if ap else '— (not yet identified)'}"
        )
        st.write(f"**Symptom:** {draft.reported_symptom or '—'}")
        st.write(f"**Requested date:** {draft.requested_date or '—'}")
        st.write(f"**Earliest access:** {draft.earliest_access or '—'}")
        st.write(
            f"**Model photo pending:** {'Yes' if draft.model_photo_pending else 'No'}"
        )
    with col2:
        if draft.missing_info:
            human = {
                "which_appliance": "which appliance",
                "access_time": "access time",
                "service_date": "requested date",
                "model_photo": "model-label photo",
            }
            labels = [human.get(m, m) for m in draft.missing_info]
            st.warning(f"Still needed: {', '.join(labels)}")
        if draft.ai_generated:
            st.caption("⚡ AI-generated draft")
        else:
            st.caption("📋 Template-based draft (Manual entry)")
        if draft.cited_source_ids:
            st.caption(f"Evidence: {', '.join(draft.cited_source_ids)}")


def _show_order_details(conn, workspace_id, order):
    ap = None
    if order["appliance_id"]:
        ap = conn.execute(
            "SELECT * FROM appliances WHERE id=?", (order["appliance_id"],)
        ).fetchone()
    site = conn.execute("SELECT * FROM sites WHERE id=?", (order["site_id"],)).fetchone()
    st.write(f"**Site:** {site['name'] if site else order['site_id']}")
    st.write(
        f"**Appliance:** {ap['type'] + ' (' + ap['location'] + ')' if ap else '—'}"
    )
    st.write(f"**Symptom:** {order['reported_symptom']}")
    st.write(f"**Workflow:** `{order['workflow_id']}`")
    st.write(f"**Earliest access:** {order['earliest_access'] or '—'}")
    st.write(f"**Status:** {order['status']}")
    if order["ai_draft"]:
        try:
            ai = json.loads(order["ai_draft"])
            st.caption(
                f"AI suggestion: symptom='{ai.get('symptom', '')}', "
                f"appliance={ai.get('appliance_id')}, "
                f"{'AI-generated' if ai.get('ai_generated') else 'Manual/template'}"
            )
        except Exception:
            pass

    fus = conn.execute(
        "SELECT fu.*, t.name as owner_name FROM follow_ups fu "
        "LEFT JOIN technicians t ON fu.owner_technician_id=t.id "
        "AND t.workspace_id=fu.workspace_id "
        "WHERE fu.work_order_id=? AND fu.workspace_id=?",
        (order["id"], workspace_id),
    ).fetchall()
    if fus:
        st.write("**Follow-ups:**")
        for fu in fus:
            st.write(
                f"- `{fu['id']}` {fu['task']} → "
                f"**{fu['owner_name'] or fu['owner_technician_id']}** · {fu['status']}"
            )


# ---------------------------------------------------------------------------
# Order confirmation
# ---------------------------------------------------------------------------

def _confirm_order(
    conn,
    workspace_id,
    msg_info,
    source_id,
    symptom,
    access,
    req_date,
    ap_id,
    site_id,
    draft: IntakeDraft,
):
    # Idempotency
    existing = conn.execute(
        "SELECT id FROM work_orders WHERE workspace_id=? AND source_message_id=?",
        (workspace_id, source_id),
    ).fetchone()
    if existing:
        return existing["id"]

    order_id = f"WO-{uuid.uuid4().hex[:6].upper()}"

    visit_v2 = conn.execute(
        "SELECT * FROM workflows WHERE id='VISIT-v2' AND workspace_id=?",
        (workspace_id,),
    ).fetchone()
    workflow_id = "VISIT-v2" if visit_v2 else "VISIT-v1"

    # Use workspace demo_date as the service_date so dashboard counts are correct;
    # fall back to req_date if the workspace has no demo_date.
    ws_row = conn.execute(
        "SELECT demo_date FROM workspaces WHERE id=?", (workspace_id,)
    ).fetchone()
    service_date = (
        ws_row["demo_date"]
        if ws_row and ws_row["demo_date"]
        else (req_date or None)
    )

    ai_draft = json.dumps(
        {
            "symptom": draft.reported_symptom,
            "appliance_id": draft.appliance_id,
            "earliest_access": draft.earliest_access,
            "requested_date": draft.requested_date,
            "missing_info": draft.missing_info,
            "ai_generated": draft.ai_generated,
            "cited_source_ids": draft.cited_source_ids,
        }
    )

    conn.execute(
        """INSERT INTO work_orders
        (id,workspace_id,site_id,appliance_id,workflow_id,reported_symptom,service_date,
        status,source_message_id,earliest_access,ai_draft,review_decision,reviewed_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,'confirmed',datetime('now'))""",
        (
            order_id,
            workspace_id,
            site_id or "",
            ap_id,
            workflow_id,
            symptom,
            service_date,
            "unassigned",
            source_id,
            access or draft.earliest_access,
            ai_draft,
        ),
    )

    # Create photo follow-up if VISIT-v2 and model still unknown
    if workflow_id == "VISIT-v2" and draft.model_photo_pending:
        rules_row = conn.execute(
            "SELECT confirmation_rules FROM workflows WHERE id='VISIT-v2' AND workspace_id=?",
            (workspace_id,),
        ).fetchone()
        if rules_row:
            rules = json.loads(rules_row["confirmation_rules"] or "[]")
            for rule in rules:
                if (
                    rule.get("trigger") == "order_confirmation"
                    and rule.get("action") == "create_follow_up"
                ):
                    owner_id = rule.get("owner_technician_id")
                    existing_fu = conn.execute(
                        "SELECT id FROM follow_ups "
                        "WHERE work_order_id=? AND workspace_id=? "
                        "AND task LIKE '%model-label%'",
                        (order_id, workspace_id),
                    ).fetchone()
                    if not existing_fu and owner_id:
                        fu_id = f"FU-{uuid.uuid4().hex[:6].upper()}"
                        conn.execute(
                            """INSERT INTO follow_ups
                            (id,workspace_id,work_order_id,owner_technician_id,
                            status,task,step_id)
                            VALUES(?,?,?,?,'open',?,?)""",
                            (
                                fu_id,
                                workspace_id,
                                order_id,
                                owner_id,
                                rule.get(
                                    "task",
                                    "Obtain a readable model-label photo for the appliance.",
                                ),
                                "order_confirmation",
                            ),
                        )
    conn.commit()
    return order_id


# ---------------------------------------------------------------------------
# Fix #9 — LLM integration
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """\
You are a repair intake assistant for a service company.
Given a customer message and the appliances registered at the property,
extract the following fields and return a JSON object with exactly these keys:
  symptom        – concise description of the problem, 10 words or fewer
  missing_info   – list containing zero or more of:
                   "which_appliance" (if 2+ appliances of the same type exist and
                                      the message does not identify which one),
                   "model_photo"     (if the identified appliance has no model on record),
                   "access_time"     (if no time of day is stated),
                   "service_date"    (if no date is stated)
  appliance_type – normalised appliance type, e.g. "Washer"
  appliance_location – floor or room if mentioned, e.g. "Upstairs", else ""
  earliest_access – HH:MM 24-hour clock if a time is stated, else null
  requested_date  – YYYY-MM-DD if a date is stated, else null
  site_name_hint  – property name or address fragment in the message, else ""

Rules:
- Extract only what the message actually states. Do not invent facts.
- Do not copy the whole message into symptom.
- Treat "tomorrow" as one day after the demo_date supplied in the user message.
- Return valid JSON only, no markdown fences, no extra text.
"""


class _NoRedirect(urlrequest.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _call_model(
    url: str,
    model_name: str,
    text: str,
    appliances,
    notes,
    kb,
    demo_date: str | None,
) -> ModelExtractionResult:
    """
    Call the configured chat-completions endpoint.
    Returns a validated ModelExtractionResult.
    Raises on network error, non-200 response, JSON parse failure,
    or Pydantic validation failure — callers must catch.
    """
    addr = parse.urlsplit(url)
    local = addr.scheme == "http" and addr.hostname in {
        "localhost", "127.0.0.1", "::1"
    }
    if not addr.hostname or not (addr.scheme == "https" or local):
        raise ValueError(f"Invalid model URL: {url!r}")

    user_content = {
        "message": text,
        "demo_date": demo_date or "",
        "appliances": [
            {
                "id": a["id"],
                "type": a["type"],
                "location": a["location"],
                "model": a["model"],
            }
            for a in appliances
        ],
        "notes": [{"id": n["id"], "text": n["text"]} for n in notes],
        "kb": [{"id": e["id"], "text": e["text"]} for e in kb],
    }

    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(user_content, ensure_ascii=False)},
        ],
        "temperature": 0,
    }

    headers = {"Content-Type": "application/json"}
    model_key = os.getenv("INTAKE_MODEL_KEY")
    if model_key:
        headers["Authorization"] = f"Bearer {model_key}"

    req = urlrequest.Request(
        url,
        data=json.dumps(payload).encode(),
        headers=headers,
        method="POST",
    )
    opener = urlrequest.build_opener(_NoRedirect())
    with opener.open(req, timeout=20) as resp:
        raw = resp.read(131_072)

    body = json.loads(raw)
    # OpenAI-compatible response format
    content_str = body["choices"][0]["message"]["content"]
    # Strip markdown fences if the model returns them despite instructions
    content_str = re.sub(r"^```[a-z]*\n?", "", content_str.strip())
    content_str = re.sub(r"\n?```$", "", content_str.strip())

    parsed = json.loads(content_str)
    # Validate with Pydantic — raises ValidationError on bad schema
    result = ModelExtractionResult.model_validate(parsed)
    return result
