"""Technician Calendar and Dispatch module."""

import json
import uuid
import streamlit as st


# ---------------------------------------------------------------------------
# Scheduling validation — pure logic, no Streamlit, testable independently
# ---------------------------------------------------------------------------

def validate_appointment(
    *,
    tech_id: str,
    start_time: str,
    end_time: str,
    service_date: str,
    shift,          # sqlite3.Row or None
    existing_orders,  # list of sqlite3.Row
    travel_minutes: int | None,
    earliest_access: str | None,
) -> list[str]:
    """
    Return a list of human-readable conflict messages.
    An empty list means the appointment is valid.

    Rules checked (all in HH:MM string comparisons — lexicographic is correct for
    zero-padded 24-hour times):
      1. Technician must have a shift on this date.
      2. Appointment must start at or after shift start.
      3. Appointment must end at or before shift end.
      4. Appointment must not overlap any existing scheduled appointment.
      5. If a travel estimate exists, the start_time must leave room for travel
         from the previous job.
      6. start_time must be at or after earliest_access (customer's window).
      7. start_time must be before end_time.
    """
    errors: list[str] = []

    # Basic sanity
    if not start_time or not end_time:
        errors.append("Start and end times are required (HH:MM).")
        return errors
    try:
        _hhmm(start_time)
        _hhmm(end_time)
    except ValueError as exc:
        errors.append(str(exc))
        return errors

    if start_time >= end_time:
        errors.append(
            f"Start time ({start_time}) must be before end time ({end_time})."
        )

    # Rule 1 — shift existence
    if not shift:
        errors.append(
            f"The selected technician has no shift on {service_date}. "
            "Choose a technician with a shift or select a different date."
        )
        return errors  # Remaining checks need a shift

    shift_start = shift["start_time"]
    shift_end = shift["end_time"]

    # Rule 2 — start within shift
    if start_time < shift_start:
        errors.append(
            f"Appointment starts at {start_time} but the shift does not begin "
            f"until {shift_start}."
        )

    # Rule 3 — end within shift
    if end_time > shift_end:
        errors.append(
            f"Appointment ends at {end_time} but the shift ends at {shift_end}."
        )

    # Rule 4 — no overlap with existing appointments
    for o in existing_orders:
        o_start = o["scheduled_start"]
        o_end = o["scheduled_end"]
        if not o_start or not o_end:
            continue
        # Overlap when new_start < existing_end AND new_end > existing_start
        if start_time < o_end and end_time > o_start:
            errors.append(
                f"Conflicts with existing appointment {o['id']} "
                f"({o_start}–{o_end})."
            )

    # Rule 5 — travel time from last job
    if travel_minutes is not None:
        last_end = max(
            (o["scheduled_end"] for o in existing_orders if o["scheduled_end"]),
            default=None,
        )
        if last_end:
            # Required start = last_end + travel_minutes
            last_h, last_m = int(last_end[:2]), int(last_end[3:5])
            required_start_minutes = last_h * 60 + last_m + travel_minutes
            required_start = f"{required_start_minutes // 60:02d}:{required_start_minutes % 60:02d}"
            if start_time < required_start:
                errors.append(
                    f"Travel from the previous job takes {travel_minutes} min. "
                    f"Earliest possible start is {required_start}, "
                    f"but {start_time} was requested."
                )

    # Rule 6 — customer access window
    if earliest_access and start_time < earliest_access:
        errors.append(
            f"Customer is not available until {earliest_access}, "
            f"but appointment is set for {start_time}."
        )

    return errors


def _hhmm(value: str) -> tuple[int, int]:
    """Parse and validate an HH:MM string; raise ValueError on bad input."""
    parts = value.strip().split(":")
    if len(parts) != 2:
        raise ValueError(f"Time '{value}' must be in HH:MM format.")
    h, m = int(parts[0]), int(parts[1])
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(f"Time '{value}' is out of range (00:00–23:59).")
    return h, m


# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------

def render(conn, workspace_id):
    st.header("Technician calendar")

    demo_date = "2026-12-10"
    ws = conn.execute(
        "SELECT demo_date FROM workspaces WHERE id=?", (workspace_id,)
    ).fetchone()
    if ws and ws["demo_date"]:
        demo_date = ws["demo_date"]

    selected_date = st.date_input(
        "Date",
        value=__import__("datetime").date.fromisoformat(demo_date),
    )
    date_str = selected_date.isoformat()

    techs = conn.execute(
        "SELECT * FROM technicians WHERE workspace_id=?", (workspace_id,)
    ).fetchall()
    if not techs:
        st.info("No technicians found.")
        return

    # Shifts for the selected date
    shifts = conn.execute(
        "SELECT * FROM shifts WHERE workspace_id=? AND date=?",
        (workspace_id, date_str),
    ).fetchall()
    shift_map = {s["technician_id"]: s for s in shifts}

    # Already-scheduled orders on this date
    orders = conn.execute(
        """SELECT wo.*, s.name as site_name, a.type as ap_type, a.location as ap_location
        FROM work_orders wo
        LEFT JOIN sites s ON wo.site_id=s.id
        LEFT JOIN appliances a ON wo.appliance_id=a.id
        WHERE wo.workspace_id=? AND wo.service_date=? AND wo.status IN ('scheduled','completed')
        ORDER BY wo.scheduled_start""",
        (workspace_id, date_str),
    ).fetchall()

    # --- Schedule view ---
    st.subheader(f"Schedule for {date_str}")
    for tech in techs:
        shift = shift_map.get(tech["id"])
        shift_txt = (
            f"Shift: {shift['start_time']}–{shift['end_time']}" if shift else "No shift"
        )
        with st.expander(f"**{tech['name']}** ({tech['role']}) · {shift_txt}"):
            tech_orders = [o for o in orders if o["technician_id"] == tech["id"]]
            if tech_orders:
                for wo in tech_orders:
                    icon = "✅" if wo["status"] == "completed" else "📅"
                    st.write(
                        f"{icon} {wo['scheduled_start']}–{wo['scheduled_end']} · "
                        f"`{wo['id']}` · {wo['site_name']} · "
                        f"{wo['ap_type']} ({wo['ap_location']})"
                    )
                    if wo["outcome"]:
                        st.caption(f"  Outcome: {wo['outcome']}")
            else:
                st.info("No scheduled visits.")

    # --- Dispatch unassigned orders ---
    unassigned = conn.execute(
        """SELECT wo.*, s.name as site_name, a.type as ap_type, a.location as ap_location
        FROM work_orders wo
        LEFT JOIN sites s ON wo.site_id=s.id
        LEFT JOIN appliances a ON wo.appliance_id=a.id
        WHERE wo.workspace_id=? AND wo.status='unassigned'
        ORDER BY wo.service_date, wo.id""",
        (workspace_id,),
    ).fetchall()

    if unassigned:
        st.divider()
        st.subheader("Dispatch unassigned orders")
        for wo in unassigned:
            # Fix #2: show the customer's requested service date, not the calendar date
            req_date_txt = f"Requested: **{wo['service_date']}**" if wo["service_date"] else "No date requested"
            with st.expander(
                f"`{wo['id']}` · {wo['site_name']} · "
                f"{wo['ap_type']} ({wo['ap_location']}) · {req_date_txt}"
            ):
                st.write(f"**Symptom:** {wo['reported_symptom']}")
                st.write(f"**Requested service date:** {wo['service_date'] or '—'}")
                st.write(f"**Earliest access:** {wo['earliest_access'] or '—'}")

                # Travel estimate to this site
                travel = conn.execute(
                    "SELECT * FROM travel_estimates WHERE workspace_id=? AND to_site_id=?",
                    (workspace_id, wo["site_id"]),
                ).fetchone()
                travel_minutes = None
                if travel:
                    from_site = conn.execute(
                        "SELECT name FROM sites WHERE id=?", (travel["from_site_id"],)
                    ).fetchone()
                    travel_minutes = travel["minutes"]
                    st.write(
                        f"**Travel estimate:** {travel_minutes} min from "
                        f"{from_site['name'] if from_site else travel['from_site_id']}"
                    )
                    st.caption(travel["source"])

                # Technician availability for the REQUESTED date, not the selected calendar date
                appt_date = wo["service_date"] or date_str
                appt_shifts = conn.execute(
                    "SELECT * FROM shifts WHERE workspace_id=? AND date=?",
                    (workspace_id, appt_date),
                ).fetchall()
                appt_shift_map = {s["technician_id"]: s for s in appt_shifts}
                appt_orders = conn.execute(
                    """SELECT * FROM work_orders
                    WHERE workspace_id=? AND service_date=? AND status='scheduled'""",
                    (workspace_id, appt_date),
                ).fetchall()

                st.write(f"**Technician availability on {appt_date}:**")
                for tech in techs:
                    s = appt_shift_map.get(tech["id"])
                    tech_today = [o for o in appt_orders if o["technician_id"] == tech["id"]]
                    last_end = max(
                        (o["scheduled_end"] for o in tech_today if o["scheduled_end"]),
                        default=None,
                    )
                    if s:
                        st.write(
                            f"  - {tech['name']}: shift {s['start_time']}–{s['end_time']}, "
                            f"last job ends {last_end or 'none'}"
                        )
                    else:
                        st.write(f"  - {tech['name']}: no shift on {appt_date}")

                # Dispatch form
                with st.form(f"dispatch_{wo['id']}"):
                    tech_options = {t["name"]: t["id"] for t in techs}
                    assigned_tech = st.selectbox(
                        "Assign to",
                        list(tech_options.keys()),
                        key=f"tech_{wo['id']}",
                    )
                    # Default times from customer's access window if available
                    default_start = wo["earliest_access"] or "09:00"
                    start_time = st.text_input(
                        "Start time (HH:MM)",
                        value=default_start,
                        key=f"start_{wo['id']}",
                    )
                    end_time = st.text_input(
                        "End time (HH:MM)",
                        value="",
                        key=f"end_{wo['id']}",
                    )
                    dispatch_btn = st.form_submit_button("✅ Confirm appointment")

                if dispatch_btn:
                    tech_id = tech_options[assigned_tech]
                    # Use the order's requested service_date, not the calendar selection
                    # Fix #2: preserve requested service_date
                    service_date_for_order = wo["service_date"] or date_str

                    # Gather the technician's shift on the ORDER's service date
                    tech_shift = conn.execute(
                        "SELECT * FROM shifts WHERE workspace_id=? AND technician_id=? AND date=?",
                        (workspace_id, tech_id, service_date_for_order),
                    ).fetchone()

                    # Gather existing appointments for this technician on that date
                    existing_appts = conn.execute(
                        """SELECT id, scheduled_start, scheduled_end FROM work_orders
                        WHERE workspace_id=? AND technician_id=? AND service_date=?
                        AND status='scheduled'""",
                        (workspace_id, tech_id, service_date_for_order),
                    ).fetchall()

                    # Fix #1: run validation before writing to the database
                    errors = validate_appointment(
                        tech_id=tech_id,
                        start_time=start_time,
                        end_time=end_time,
                        service_date=service_date_for_order,
                        shift=tech_shift,
                        existing_orders=existing_appts,
                        travel_minutes=travel_minutes,
                        earliest_access=wo["earliest_access"],
                    )

                    if errors:
                        # Fix #1: do not modify the work order on conflict
                        st.error("⚠️ Scheduling conflict — appointment not saved:")
                        for msg in errors:
                            st.write(f"  • {msg}")
                    else:
                        # Fix #2: set service_date to the ORDER's requested date
                        conn.execute(
                            """UPDATE work_orders
                            SET status='scheduled', technician_id=?,
                                service_date=?, scheduled_start=?, scheduled_end=?
                            WHERE id=? AND workspace_id=?""",
                            (
                                tech_id,
                                service_date_for_order,
                                start_time,
                                end_time,
                                wo["id"],
                                workspace_id,
                            ),
                        )
                        conn.commit()
                        tech_name = next(
                            t["name"] for t in techs if t["id"] == tech_id
                        )
                        st.success(
                            f"Appointment confirmed: {tech_name} on "
                            f"{service_date_for_order} at {start_time}–{end_time}"
                        )
                        st.rerun()

    # --- Field report entry ---
    scheduled = conn.execute(
        """SELECT wo.*, s.name as site_name, a.type as ap_type
        FROM work_orders wo
        LEFT JOIN sites s ON wo.site_id=s.id
        LEFT JOIN appliances a ON wo.appliance_id=a.id
        WHERE wo.workspace_id=? AND wo.service_date=? AND wo.status='scheduled'""",
        (workspace_id, date_str),
    ).fetchall()

    if scheduled:
        st.divider()
        st.subheader("Record field report")
        for wo in scheduled:
            with st.expander(f"`{wo['id']}` · {wo['site_name']} · {wo['ap_type']}"):
                with st.form(f"field_{wo['id']}"):
                    findings = st.text_area(
                        "Findings and work done",
                        placeholder="e.g. Checked the upstairs washer. No parts installed.",
                    )
                    materials_input = st.text_input(
                        "Materials used (e.g. Hose clamp x1)",
                        placeholder="Leave blank if none",
                    )
                    actual_min = st.number_input(
                        "Minutes worked", min_value=0, value=45, step=5
                    )
                    outcome = st.text_input(
                        "Outcome / next action",
                        placeholder="e.g. Follow up for model-label photo",
                    )
                    complete_btn = st.form_submit_button("✅ Complete visit")

                if complete_btn:
                    note_id = f"NOTE-{uuid.uuid4().hex[:6].upper()}"
                    conn.execute(
                        """INSERT INTO source_notes
                        (id,workspace_id,work_order_id,author_technician_id,text)
                        VALUES(?,?,?,?,?)""",
                        (
                            note_id,
                            workspace_id,
                            wo["id"],
                            wo["technician_id"] or "TECH-01",
                            findings,
                        ),
                    )
                    mats = None
                    if materials_input.strip():
                        mats = json.dumps(
                            [{"item": materials_input.strip(), "quantity": 1}]
                        )
                    conn.execute(
                        """UPDATE work_orders
                        SET status='completed', outcome=?, actual_minutes=?,
                            materials_used=?, field_note_id=?,
                            completed_at=datetime('now')
                        WHERE id=? AND workspace_id=?""",
                        (outcome, actual_min, mats, note_id, wo["id"], workspace_id),
                    )
                    conn.commit()
                    st.success(f"Visit completed. Field note saved as `{note_id}`.")
                    st.rerun()
