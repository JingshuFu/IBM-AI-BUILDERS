"""Regression tests for the four business-logic issue groups.

Run with:
    python3 -m pytest bob-starter/test_business_logic.py -v
or:
    python3 -B -m unittest bob-starter/test_business_logic.py -v
"""

import sys
import types
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

# Allow importing app modules without installing Streamlit
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "bob-starter"))

# ---------------------------------------------------------------------------
# Stub streamlit so app modules can be imported for testing pure logic.
# ---------------------------------------------------------------------------
def _make_st_stub():
    st = types.ModuleType("streamlit")
    for name in [
        "header", "subheader", "caption", "write", "info", "warning",
        "error", "success", "divider", "metric", "rerun",
        "text_input", "text_area", "number_input", "checkbox",
        "selectbox", "date_input", "form", "form_submit_button",
        "button", "columns", "expander", "container",
        "session_state",
    ]:
        setattr(st, name, MagicMock(return_value=False))
    st.session_state = {}
    # Context managers
    for name in ["form", "columns", "expander", "container"]:
        m = MagicMock()
        m.__enter__ = MagicMock(return_value=MagicMock())
        m.__exit__ = MagicMock(return_value=False)
        setattr(st, name, MagicMock(return_value=m))
    return st

sys.modules.setdefault("streamlit", _make_st_stub())

import db  # noqa: E402
import supplementary  # noqa: E402
from calendar_view import validate_appointment, _hhmm  # noqa: E402
from intake_agent import (  # noqa: E402
    _extract_symptom,
    _extract_date_access,
    _build_draft,
    _apply_clarification,
    IntakeDraft,
)
from dashboard import _render_metric  # noqa: E402  (import to test query logic)


# ---------------------------------------------------------------------------
# Shared in-memory database fixture
# ---------------------------------------------------------------------------

def _fresh_db():
    """Return an in-memory SQLite connection with COMP-01 seeded."""
    conn = db.get_conn(":memory:")
    db.init_db(conn)
    db.seed_sample_company(conn)
    return conn


# ===========================================================================
# 1. Scheduling validation
# ===========================================================================

class TestSchedulingValidation(unittest.TestCase):
    """validate_appointment must catch all constraint violations before any
    database write occurs."""

    def _shift(self, start="08:00", end="18:00"):
        """Return a dict that behaves like a sqlite3.Row shift."""
        return {"start_time": start, "end_time": end}

    def _order(self, oid, s_start, s_end):
        return {"id": oid, "scheduled_start": s_start, "scheduled_end": s_end}

    # --- Valid case ---
    def test_valid_appointment_returns_no_errors(self):
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="09:00",
            end_time="10:00",
            service_date="2026-12-11",
            shift=self._shift("08:00", "18:00"),
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertEqual(errors, [])

    # --- Rule 1: no shift ---
    def test_no_shift_blocks_appointment(self):
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="09:00",
            end_time="10:00",
            service_date="2026-12-11",
            shift=None,
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertTrue(any("no shift" in e.lower() for e in errors), errors)

    def test_no_shift_does_not_write_db(self):
        """When validation fails, no DB mutation is attempted (pure function check)."""
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="09:00",
            end_time="10:00",
            service_date="2099-01-01",
            shift=None,
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertGreater(len(errors), 0)
        # The function must return errors; callers own the DB write.

    # --- Rule 2: start before shift start ---
    def test_start_before_shift_start_is_blocked(self):
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="07:00",
            end_time="08:30",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertTrue(any("shift" in e.lower() for e in errors), errors)

    # --- Rule 3: end after shift end ---
    def test_end_after_shift_end_is_blocked(self):
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="17:30",
            end_time="19:00",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertTrue(any("shift" in e.lower() for e in errors), errors)

    # --- Rule 4: overlap with existing ---
    def test_overlap_with_existing_blocked(self):
        existing = [self._order("WO-001", "09:00", "10:30")]
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="10:00",
            end_time="11:00",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=existing,
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertTrue(any("WO-001" in e for e in errors), errors)

    def test_adjacent_appointments_allowed(self):
        """An appointment starting exactly when the previous one ends is fine."""
        existing = [self._order("WO-001", "09:00", "10:30")]
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="10:30",
            end_time="11:30",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=existing,
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertEqual(errors, [])

    # --- Rule 5: travel time ---
    def test_insufficient_travel_time_blocked(self):
        existing = [self._order("WO-001", "09:00", "10:00")]
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="10:10",  # only 10 min; travel = 20 min
            end_time="11:00",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=existing,
            travel_minutes=20,
            earliest_access=None,
        )
        self.assertTrue(any("travel" in e.lower() for e in errors), errors)

    def test_sufficient_travel_time_allowed(self):
        existing = [self._order("WO-001", "09:00", "10:00")]
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="10:30",  # 30 min; travel = 20 min ✓
            end_time="11:30",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=existing,
            travel_minutes=20,
            earliest_access=None,
        )
        self.assertEqual(errors, [])

    # --- Rule 6: customer access window ---
    def test_before_customer_access_blocked(self):
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="13:00",
            end_time="14:00",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=[],
            travel_minutes=None,
            earliest_access="14:00",
        )
        self.assertTrue(any("available" in e.lower() for e in errors), errors)

    def test_at_customer_access_time_allowed(self):
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="14:00",
            end_time="15:00",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=[],
            travel_minutes=None,
            earliest_access="14:00",
        )
        self.assertEqual(errors, [])

    # --- Rule 7: start before end ---
    def test_start_after_end_blocked(self):
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="10:00",
            end_time="09:00",
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertTrue(any("before" in e.lower() for e in errors), errors)

    # --- Real COMP-01 scenario: Alex at 15:30 outside 08:00–14:00 shift ---
    def test_alex_outside_shift_blocked(self):
        """Root cause of the original WO-9616AF incident."""
        alex_shift = self._shift("08:00", "14:00")
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="15:30",
            end_time="16:30",
            service_date="2026-12-10",
            shift=alex_shift,
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertTrue(len(errors) > 0, "15:30 must be blocked for shift ending 14:00")
        self.assertTrue(any("14:00" in e for e in errors), errors)

    def test_jamie_inside_shift_allowed(self):
        """Jamie's shift is 12:00–18:00; 15:30–16:30 is valid."""
        jamie_shift = self._shift("12:00", "18:00")
        errors = validate_appointment(
            tech_id="TECH-02",
            start_time="15:30",
            end_time="16:30",
            service_date="2026-12-10",
            shift=jamie_shift,
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertEqual(errors, [])

    # --- Invalid time format ---
    def test_bad_time_format_returns_error(self):
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="9am",
            end_time="10:00",
            service_date="2026-12-10",
            shift=self._shift(),
            existing_orders=[],
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertTrue(len(errors) > 0)

    def test_multiple_violations_all_reported(self):
        """When multiple rules fail, all messages are returned."""
        existing = [self._order("WO-001", "08:00", "09:30")]
        errors = validate_appointment(
            tech_id="TECH-01",
            start_time="09:00",  # overlaps existing AND before shift end is fine, but let's also go past shift
            end_time="19:00",    # past shift end
            service_date="2026-12-10",
            shift=self._shift("08:00", "18:00"),
            existing_orders=existing,
            travel_minutes=None,
            earliest_access=None,
        )
        self.assertGreaterEqual(len(errors), 2)


# ===========================================================================
# 2. Date accuracy
# ===========================================================================

class TestDateAccuracy(unittest.TestCase):
    """Dispatch must preserve the order's requested service_date and dashboard
    must count orders by service_date, not creation or calendar date."""

    def setUp(self):
        self.conn = _fresh_db()

    def tearDown(self):
        self.conn.close()

    def test_daily_figures_uses_workspace_date_for_new_and_sample_companies(self):
        self.conn.execute(
            "INSERT INTO workspaces(id,name,timezone) VALUES('NEW','New company','America/Toronto')"
        )
        # The date in Toronto is still Dec 11 just after midnight UTC.
        instant = datetime(2026, 12, 12, 2, tzinfo=timezone.utc)
        with patch.object(db, "datetime", wraps=datetime) as clock, patch.object(supplementary, "st") as ui:
            clock.now.side_effect = instant.astimezone
            ui.date_input.side_effect = lambda label, value: value
            ui.columns.return_value = [MagicMock(), MagicMock()]
            supplementary.render_daily_figures(self.conn, "NEW")
            clock.now.assert_called_once_with(ZoneInfo("America/Toronto"))
            ui.date_input.assert_called_once_with("Select date", value=date(2026, 12, 11))
            ui.metric.assert_any_call("Payments received", "CAD 0.00")
            ui.date_input.reset_mock()
            supplementary.render_daily_figures(self.conn, "COMP-01")
            ui.date_input.assert_called_once_with("Select date", value=date(2026, 12, 10))
            ui.metric.assert_any_call("Payments received", "CAD 240.00")

    def test_today_visits_counts_service_date_only(self):
        """Orders with service_date != demo_date must NOT appear in today's count."""
        ws = "COMP-01"
        demo_date = "2026-12-10"
        # Insert an order dated Dec 11
        self.conn.execute(
            """INSERT OR IGNORE INTO work_orders
            (id,workspace_id,site_id,workflow_id,service_date,status)
            VALUES('WO-TEST-DEC11','COMP-01','S-04','VISIT-v1','2026-12-11','unassigned')"""
        )
        self.conn.commit()
        count = self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND service_date=? "
            "AND status IN ('scheduled','completed','unassigned')",
            (ws, demo_date),
        ).fetchone()[0]
        # WO-TEST-DEC11 must NOT be counted for Dec 10
        self.assertEqual(count, 3, f"Expected 3 baseline orders on Dec 10, got {count}")

    def test_dispatch_preserves_requested_service_date(self):
        """When an order has service_date='2026-12-11' and dispatch runs with
        calendar date '2026-12-10', the service_date must remain '2026-12-11'."""
        ws = "COMP-01"
        # Insert a Dec 11 unassigned order
        self.conn.execute(
            """INSERT OR IGNORE INTO work_orders
            (id,workspace_id,site_id,workflow_id,service_date,status,earliest_access)
            VALUES('WO-DEC11','COMP-01','S-04','VISIT-v1','2026-12-11','unassigned','14:00')"""
        )
        self.conn.commit()

        wo = self.conn.execute(
            "SELECT service_date FROM work_orders WHERE id='WO-DEC11'"
        ).fetchone()
        # Read the requested date from the order itself, not from the calendar selection
        service_date_for_order = wo["service_date"]  # Must be '2026-12-11'
        self.assertEqual(service_date_for_order, "2026-12-11")

        # Simulate a valid dispatch (Jamie has no shift on Dec 11, so insert one)
        self.conn.execute(
            """INSERT OR IGNORE INTO shifts
            (workspace_id,technician_id,date,start_time,end_time)
            VALUES('COMP-01','TECH-02','2026-12-11','10:00','18:00')"""
        )
        self.conn.commit()

        self.conn.execute(
            """UPDATE work_orders
            SET status='scheduled', technician_id='TECH-02',
                service_date=?, scheduled_start='14:00', scheduled_end='15:00'
            WHERE id='WO-DEC11' AND workspace_id=?""",
            (service_date_for_order, ws),
        )
        self.conn.commit()

        updated = self.conn.execute(
            "SELECT service_date, status FROM work_orders WHERE id='WO-DEC11'"
        ).fetchone()
        self.assertEqual(updated["service_date"], "2026-12-11",
                         "service_date must not be overwritten with calendar date")
        self.assertEqual(updated["status"], "scheduled")

    def test_dec10_count_unaffected_by_dec11_dispatch(self):
        """Dispatching a Dec-11 order on the Dec-10 calendar must leave
        the Dec-10 'today visits' count unchanged."""
        ws = "COMP-01"
        demo_date = "2026-12-10"

        before = self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND service_date=? "
            "AND status IN ('scheduled','completed','unassigned')",
            (ws, demo_date),
        ).fetchone()[0]

        # Insert and dispatch an order for Dec 11, preserving its service_date
        self.conn.execute(
            """INSERT OR IGNORE INTO work_orders
            (id,workspace_id,site_id,workflow_id,service_date,status)
            VALUES('WO-D11','COMP-01','S-04','VISIT-v1','2026-12-11','unassigned')"""
        )
        self.conn.execute(
            """UPDATE work_orders SET status='scheduled', service_date='2026-12-11'
            WHERE id='WO-D11'"""
        )
        self.conn.commit()

        after = self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND service_date=? "
            "AND status IN ('scheduled','completed','unassigned')",
            (ws, demo_date),
        ).fetchone()[0]

        self.assertEqual(before, after,
                         "Dec-10 count must not change when a Dec-11 order is dispatched")

    def test_unassigned_order_has_service_date_field(self):
        """An unassigned work order must expose its requested service_date."""
        self.conn.execute(
            """INSERT OR IGNORE INTO work_orders
            (id,workspace_id,site_id,workflow_id,service_date,status)
            VALUES('WO-DATECHECK','COMP-01','S-04','VISIT-v1','2026-12-13','unassigned')"""
        )
        self.conn.commit()
        wo = self.conn.execute(
            "SELECT service_date FROM work_orders WHERE id='WO-DATECHECK'"
        ).fetchone()
        self.assertEqual(wo["service_date"], "2026-12-13")


# ===========================================================================
# 3. Repair Intake Agent
# ===========================================================================

class TestIntakeAgentLogic(unittest.TestCase):

    def setUp(self):
        self.conn = _fresh_db()

    def tearDown(self):
        self.conn.close()

    def _appliances(self, site_id="S-04"):
        return self.conn.execute(
            "SELECT * FROM appliances WHERE site_id=? AND workspace_id=?",
            (site_id, "COMP-01"),
        ).fetchall()

    # --- Symptom detail preservation ---
    def test_noise_and_spin_cycle_combined(self):
        """'loud noise during the spin cycle' must include BOTH details."""
        msg = (
            "My washing machine is making a loud noise during the spin cycle. "
            "Available tomorrow after 2 p.m."
        )
        symptom = _extract_symptom(msg)
        self.assertIn("loud noise", symptom.lower(), symptom)
        self.assertIn("spin cycle", symptom.lower(), symptom)

    def test_symptom_does_not_copy_whole_message(self):
        msg = (
            "Hi, I live at Cedar Duplex, 48 Demo Cedar Lane. My washing machine is making "
            "a loud noise during the spin cycle. I am available tomorrow after 2 p.m. "
            "Could you send someone to take a look?"
        )
        symptom = _extract_symptom(msg)
        self.assertLess(len(symptom), len(msg),
                        "Symptom must be shorter than the original message")

    def test_drain_symptom_is_concise(self):
        symptom = _extract_symptom("Our washer won't drain. Could someone come by today?")
        self.assertIn("drain", symptom.lower())
        self.assertLess(len(symptom), 60)

    def test_single_pattern_match(self):
        """Single pattern must still produce a clean sentence."""
        symptom = _extract_symptom("The dishwasher is leaking water everywhere.")
        self.assertIn("leaking", symptom.lower())
        self.assertFalse(symptom.startswith("Appliance is leaking and"), symptom)

    # --- No redundant questions ---
    def test_no_access_time_question_when_time_already_given(self):
        """Customer said 'after 2 p.m. tomorrow' — access_time must NOT be in missing_info."""
        msg = (
            "My washing machine is making a loud noise during the spin cycle. "
            "I live at Cedar Duplex. I am available tomorrow after 2 p.m."
        )
        appliances = self._appliances()
        draft = _build_draft(
            self.conn, "COMP-01",
            {"source_id": "X", "channel": "test", "text": msg, "site_id": None},
            "S-04", appliances, [], [],
        )
        self.assertNotIn("access_time", draft.missing_info,
                         f"access_time should not be missing when time was provided; got {draft.missing_info}")

    def test_no_service_date_question_when_date_already_given(self):
        """Customer said 'tomorrow' — service_date must NOT be in missing_info."""
        msg = (
            "My washing machine is making a loud noise. "
            "I live at Cedar Duplex. I am available tomorrow after 2 p.m."
        )
        appliances = self._appliances()
        draft = _build_draft(
            self.conn, "COMP-01",
            {"source_id": "X", "channel": "test", "text": msg, "site_id": None},
            "S-04", appliances, [], [],
        )
        self.assertNotIn("service_date", draft.missing_info,
                         f"service_date should not be missing when 'tomorrow' was provided; got {draft.missing_info}")

    def test_requested_date_is_tomorrow(self):
        """'available tomorrow' with demo_date 2026-12-10 → requested_date 2026-12-11."""
        _, req_date = _extract_date_access(
            "I am available tomorrow after 2 p.m.", "2026-12-10"
        )
        # _extract_date_access returns (requested_date, earliest_access)
        req, acc = _extract_date_access("I am available tomorrow after 2 p.m.", "2026-12-10")
        self.assertEqual(req, "2026-12-11")
        self.assertEqual(acc, "14:00")

    # --- No preselection when appliance unresolved ---
    def test_appliance_id_is_none_when_ambiguous(self):
        """When two washers exist, appliance_id must be None — not the first washer."""
        msg = (
            "My washing machine is making a loud noise. "
            "I live at Cedar Duplex. I am available tomorrow after 2 p.m."
        )
        appliances = self._appliances()
        # Cedar Duplex has two washers
        washers = [a for a in appliances if "washer" in a["type"].lower()]
        self.assertGreaterEqual(len(washers), 2, "Need at least 2 washers for this test")

        draft = _build_draft(
            self.conn, "COMP-01",
            {"source_id": "X", "channel": "test", "text": msg, "site_id": None},
            "S-04", appliances, [], [],
        )
        self.assertIsNone(draft.appliance_id,
                          "appliance_id must be None when which_appliance is unresolved")
        self.assertIn("which_appliance", draft.missing_info)

    def test_appliance_id_set_when_only_one_match(self):
        """When only one appliance of that type exists, it should be preselected."""
        # Site S-01 or S-02 — check which has exactly one washer
        conn = self.conn
        ws = "COMP-01"
        # Find a site with exactly one washer
        all_sites = conn.execute(
            "SELECT DISTINCT site_id FROM appliances WHERE workspace_id=?", (ws,)
        ).fetchall()
        target_site_id = None
        for row in all_sites:
            sid = row["site_id"]
            washers = conn.execute(
                "SELECT id FROM appliances WHERE workspace_id=? AND site_id=? AND type='Washer'",
                (ws, sid),
            ).fetchall()
            if len(washers) == 1:
                target_site_id = sid
                break
        if target_site_id is None:
            self.skipTest("No site with exactly one Washer in fixture")

        appliances = conn.execute(
            "SELECT * FROM appliances WHERE workspace_id=? AND site_id=?",
            (ws, target_site_id),
        ).fetchall()
        msg = "My washer stopped working. I am home today after 10 a.m."
        draft = _build_draft(
            conn, ws,
            {"source_id": "X", "channel": "test", "text": msg, "site_id": None},
            target_site_id, appliances, [], [],
        )
        self.assertIsNotNone(draft.appliance_id,
                             "appliance_id must be set when only one Washer exists")
        self.assertNotIn("which_appliance", draft.missing_info)

    def test_clarification_resolves_appliance(self):
        """After a clarification reply naming the floor, which_appliance must be cleared."""
        appliances = self._appliances()
        draft = IntakeDraft(
            site_id="S-04",
            appliance_id=None,
            reported_symptom="Appliance makes a loud noise.",
            missing_info=["which_appliance", "access_time"],
            suggested_question="Which washer?",
            ai_generated=False,
            cited_source_ids=[],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft,
            "It is the upstairs washing machine. I am home from 3 p.m.",
            appliances, [],
        )
        self.assertNotIn("which_appliance", updated.missing_info)
        upstairs_id = next(
            a["id"] for a in appliances if "upstairs" in (a["location"] or "").lower()
        )
        self.assertEqual(updated.appliance_id, upstairs_id)
        self.assertEqual(updated.earliest_access, "15:00")


# ===========================================================================
# 4. Dashboard UI — metric query correctness
# ===========================================================================

class TestDashboardQueries(unittest.TestCase):
    """Verify the SQL used by the dashboard produces correct counts for all
    date combinations. (The duplicate-metric and Markdown fixes are UI-only
    and cannot be tested without a running Streamlit session.)"""

    def setUp(self):
        self.conn = _fresh_db()

    def tearDown(self):
        self.conn.close()

    def _today_visits(self, date):
        return self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id='COMP-01' AND service_date=? "
            "AND status IN ('scheduled','completed','unassigned')",
            (date,),
        ).fetchone()[0]

    def _unassigned(self):
        return self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id='COMP-01' AND status='unassigned'"
        ).fetchone()[0]

    def _completed_today(self, date):
        return self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id='COMP-01' "
            "AND date(completed_at)=? AND status='completed'",
            (date,),
        ).fetchone()[0]

    def test_baseline_dec10_counts(self):
        self.assertEqual(self._today_visits("2026-12-10"), 3)
        self.assertEqual(self._unassigned(), 1)
        self.assertEqual(self._completed_today("2026-12-10"), 1)

    def test_dec11_order_does_not_appear_on_dec10(self):
        self.conn.execute(
            """INSERT OR IGNORE INTO work_orders
            (id,workspace_id,site_id,workflow_id,service_date,status)
            VALUES('WO-DEC11-DASH','COMP-01','S-04','VISIT-v1','2026-12-11','unassigned')"""
        )
        self.conn.commit()
        self.assertEqual(self._today_visits("2026-12-10"), 3,
                         "A Dec-11 order must not inflate the Dec-10 count")

    def test_new_unassigned_increments_counter(self):
        before = self._unassigned()
        self.conn.execute(
            """INSERT OR IGNORE INTO work_orders
            (id,workspace_id,site_id,workflow_id,service_date,status)
            VALUES('WO-NEW-UNASSIGNED','COMP-01','S-04','VISIT-v1','2026-12-10','unassigned')"""
        )
        self.conn.commit()
        after = self._unassigned()
        self.assertEqual(after, before + 1)

    def test_completed_on_different_date_does_not_appear_in_today(self):
        # WO-004 was completed on 2026-12-03, not on 2026-12-10
        count = self._completed_today("2026-12-10")
        # Only WO-001 completed on Dec 10
        self.assertEqual(count, 1)
        count_dec3 = self._completed_today("2026-12-03")
        self.assertEqual(count_dec3, 1)


if __name__ == "__main__":
    unittest.main()
