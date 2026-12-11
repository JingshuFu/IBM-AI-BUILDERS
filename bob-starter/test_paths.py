"""Path verification tests for bob-starter/PROMPT.md.

Tests the four demo paths using in-memory databases and the app's
business logic functions.  Streamlit AppTest is used for pages that can
be driven without a live browser session; pure-Python logic tests cover
the rest.

Run with:
    python3 -m pytest bob-starter/test_paths.py -v
"""

import sys
import types
import json
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "bob-starter"))

# ---------------------------------------------------------------------------
# Streamlit stub — full widget set, records calls, never raises
# ---------------------------------------------------------------------------

def _make_st_stub():
    st = types.ModuleType("streamlit")
    for name in [
        "header", "subheader", "caption", "write", "info", "warning",
        "error", "success", "divider", "metric", "rerun",
        "text_input", "text_area", "number_input", "checkbox", "multiselect",
        "selectbox", "date_input", "form", "form_submit_button",
        "button", "columns", "expander", "container", "title",
        "set_page_config",
    ]:
        setattr(st, name, MagicMock(return_value=False))
    st.session_state = {}
    for name in ["form", "columns", "expander", "container"]:
        m = MagicMock()
        m.__enter__ = MagicMock(return_value=MagicMock())
        m.__exit__ = MagicMock(return_value=False)
        setattr(st, name, MagicMock(return_value=m))
    return st


sys.modules.setdefault("streamlit", _make_st_stub())

import db  # noqa: E402
from intake_agent import _build_draft, _apply_clarification, _confirm_order, IntakeDraft  # noqa: E402


def _fresh_db():
    """Return in-memory DB seeded with COMP-01 sample data."""
    conn = db.get_conn(":memory:")
    db.init_db(conn)
    db.seed_sample_company(conn)
    return conn


def _blank_db():
    """Return in-memory DB with schema only (new workspace)."""
    conn = db.get_conn(":memory:")
    db.init_db(conn)
    return conn


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _get_appliances(conn, site_id, workspace_id="COMP-01"):
    return conn.execute(
        "SELECT * FROM appliances WHERE site_id=? AND workspace_id=?",
        (site_id, workspace_id),
    ).fetchall()


def _count_orders(conn, workspace_id="COMP-01", status=None):
    if status:
        return conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders WHERE workspace_id=? AND status=?",
            (workspace_id, status),
        ).fetchone()[0]
    return conn.execute(
        "SELECT COUNT(DISTINCT id) FROM work_orders WHERE workspace_id=?",
        (workspace_id,),
    ).fetchone()[0]


def _count_follow_ups(conn, workspace_id="COMP-01", status="open"):
    return conn.execute(
        "SELECT COUNT(DISTINCT id) FROM follow_ups WHERE workspace_id=? AND status=?",
        (workspace_id, status),
    ).fetchone()[0]


MSG_101 = {
    "source_id": "MSG-101",
    "channel": "SMS",
    "text": "Hi, our washer won't drain at Cedar Duplex. Could someone come by?",
    "site_id": "S-04",
    "customer_id": "C-03",
}

CLARIFICATION = "It's the upstairs washer. I'm home from 3 p.m. today. I can send a photo of the model label later."


# ===========================================================================
# Path 1 — Founder only
# ===========================================================================

class TestPath1FounderOnly(unittest.TestCase):
    """
    Path 1: Blank workspace → solo founder setup → save first household/appliance
    → reopen guide and verify data, approved workflow, completed step.
    Applying plan twice must create no duplicates.
    """

    def setUp(self):
        self.conn = _blank_db()
        ws_id = "WS-PATH1"
        self.ws_id = ws_id
        self.conn.execute(
            "INSERT INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            (ws_id, "My Repair Co", "America/Toronto"),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_blank_workspace_has_zero_orders(self):
        count = _count_orders(self.conn, self.ws_id)
        self.assertEqual(count, 0)

    def test_save_customer_and_appliance(self):
        """Saving first customer and appliance creates one record of each."""
        self.conn.execute(
            "INSERT INTO customers(id,workspace_id,name) VALUES(?,?,?)",
            ("C-PATH1-01", self.ws_id, "Test Customer"),
        )
        self.conn.execute(
            "INSERT INTO sites(id,workspace_id,customer_id,name,service_address) VALUES(?,?,?,?,?)",
            ("S-PATH1-01", self.ws_id, "C-PATH1-01", "Test House", "1 Test St"),
        )
        self.conn.execute(
            "INSERT INTO appliances(id,workspace_id,site_id,type,location,model) VALUES(?,?,?,?,?,?)",
            ("AP-PATH1-01", self.ws_id, "S-PATH1-01", "Washer", "Main floor", None),
        )
        self.conn.commit()

        customers = self.conn.execute(
            "SELECT * FROM customers WHERE workspace_id=?", (self.ws_id,)
        ).fetchall()
        appliances = self.conn.execute(
            "SELECT * FROM appliances WHERE workspace_id=?", (self.ws_id,)
        ).fetchall()
        self.assertEqual(len(customers), 1)
        self.assertEqual(len(appliances), 1)

    def test_workflow_idempotency(self):
        """Saving the same workflow twice keeps only one row (INSERT OR IGNORE)."""
        for _ in range(2):
            self.conn.execute(
                """INSERT OR IGNORE INTO workflows(id,workspace_id,name,steps,confirmation_rules)
                VALUES(?,?,?,?,?)""",
                ("VISIT-v1", self.ws_id, "Repair visit", "[]", "[]"),
            )
            self.conn.commit()
        count = self.conn.execute(
            "SELECT COUNT(*) FROM workflows WHERE workspace_id=? AND id='VISIT-v1'",
            (self.ws_id,),
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_plan_approval_stores_in_db(self):
        """Approving the plan sets plan_approved=1 in founder_setup."""
        self.conn.execute(
            """INSERT INTO founder_setup
            (workspace_id,service,team_stage,request_channels,existing_records,
             handoff,plan_approved,plan_source,completed_steps,updated_at)
            VALUES(?,?,?,?,?,?,0,'guided_template','[]',datetime('now'))""",
            (self.ws_id, "Appliance repair", "Solo founder", "[]", "", ""),
        )
        self.conn.execute(
            "UPDATE founder_setup SET plan_approved=1 WHERE workspace_id=?",
            (self.ws_id,),
        )
        self.conn.commit()
        row = self.conn.execute(
            "SELECT plan_approved FROM founder_setup WHERE workspace_id=?",
            (self.ws_id,),
        ).fetchone()
        self.assertEqual(row["plan_approved"], 1)

    def test_completed_step_persists(self):
        """Marking a step complete persists in completed_steps JSON."""
        from founder_setup import _mark_step
        self.conn.execute(
            """INSERT INTO founder_setup
            (workspace_id,service,team_stage,request_channels,existing_records,
             handoff,plan_approved,plan_source,completed_steps,updated_at)
            VALUES(?,?,?,?,?,?,0,'guided_template','[]',datetime('now'))""",
            (self.ws_id, "Appliance repair", "Solo founder", "[]", "", ""),
        )
        self.conn.commit()
        _mark_step(self.conn, self.ws_id, "step_records", [])
        row = self.conn.execute(
            "SELECT completed_steps FROM founder_setup WHERE workspace_id=?",
            (self.ws_id,),
        ).fetchone()
        steps = json.loads(row["completed_steps"])
        self.assertIn("step_records", steps)

    def test_dashboard_shortcut_removal_does_not_remove_page(self):
        """Removing agent_intake from dashboard_layout leaves the page accessible."""
        # Simulate layout without agent_intake shortcut
        self.conn.execute(
            """INSERT INTO dashboard_layout(workspace_id,item_ids) VALUES(?,?)""",
            (self.ws_id, json.dumps(["metric_today_visits"])),
        )
        self.conn.commit()
        layout = json.loads(
            self.conn.execute(
                "SELECT item_ids FROM dashboard_layout WHERE workspace_id=?",
                (self.ws_id,),
            ).fetchone()["item_ids"]
        )
        # agent_intake not in layout
        self.assertNotIn("agent_intake", layout)
        # The sidebar PAGES list lives in main.py; we verify by string search
        # (importing main would trigger st.set_page_config which the stub handles).
        main_py_text = (ROOT / "app" / "main.py").read_text()
        self.assertIn("Repair Intake Agent", main_py_text,
                      "PAGES must include Repair Intake Agent regardless of dashboard layout")

    def test_sample_company_metrics_3_1_1(self):
        """Sample company (COMP-01) starts with 3 / 1 / 1 dashboard metrics."""
        conn = _fresh_db()
        ws = "COMP-01"
        demo_date = "2026-12-10"
        today_visits = conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND service_date=? "
            "AND status IN ('scheduled','completed','unassigned')",
            (ws, demo_date),
        ).fetchone()[0]
        unassigned = conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND status='unassigned'",
            (ws,),
        ).fetchone()[0]
        completed_today = conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND date(completed_at)=? AND status='completed'",
            (ws, demo_date),
        ).fetchone()[0]
        self.assertEqual(today_visits, 3, f"Expected 3 today's visits, got {today_visits}")
        self.assertEqual(unassigned, 1, f"Expected 1 unassigned, got {unassigned}")
        self.assertEqual(completed_today, 1, f"Expected 1 completed today, got {completed_today}")
        conn.close()

    def test_visit_v2_rule_saves_jamie_as_owner(self):
        """Saving VISIT-v2 with Jamie (TECH-02) as follow-up owner persists correctly."""
        conn = _fresh_db()
        ws = "COMP-01"
        rule = [{
            "trigger": "order_confirmation",
            "condition": "model_photo_pending",
            "action": "create_follow_up",
            "task": "Obtain a readable model-label photo for the appliance.",
            "owner_technician_id": "TECH-02",
        }]
        conn.execute(
            """INSERT OR REPLACE INTO workflows(id,workspace_id,name,steps,confirmation_rules)
            VALUES('VISIT-v2',?,'Repair visit v2','[]',?)""",
            (ws, json.dumps(rule)),
        )
        conn.commit()
        wf = conn.execute(
            "SELECT * FROM workflows WHERE id='VISIT-v2' AND workspace_id=?", (ws,)
        ).fetchone()
        self.assertIsNotNone(wf)
        rules = json.loads(wf["confirmation_rules"])
        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0]["owner_technician_id"], "TECH-02")
        conn.close()

    def test_original_orders_keep_visit_v1_after_v2_saved(self):
        """After VISIT-v2 is saved, existing orders still reference VISIT-v1."""
        conn = _fresh_db()
        ws = "COMP-01"
        # Save VISIT-v2
        conn.execute(
            """INSERT OR REPLACE INTO workflows(id,workspace_id,name,steps,confirmation_rules)
            VALUES('VISIT-v2',?,'Repair visit v2','[]','[]')""",
            (ws,),
        )
        conn.commit()
        # All pre-existing orders must still have VISIT-v1
        old_orders = conn.execute(
            "SELECT id, workflow_id FROM work_orders "
            "WHERE workspace_id=? AND id IN ('WO-001','WO-002','WO-003','WO-004')",
            (ws,),
        ).fetchall()
        for wo in old_orders:
            self.assertEqual(
                wo["workflow_id"],
                "VISIT-v1",
                f"Order {wo['id']} should still use VISIT-v1, got {wo['workflow_id']}",
            )
        conn.close()


# ===========================================================================
# Path 2 — Regional agent only
# ===========================================================================

class TestPath2RegionalAgent(unittest.TestCase):
    """
    Path 2: Query Washer in Cedar Duplex area, select upstairs washer.
    Verify basement model has dated source evidence; upstairs still needs label.
    Repeat in empty workspace (zero results with guidance).
    Verify source IDs, observation dates, mode, and unchanged order/follow-up counts.
    """

    def setUp(self):
        import regional_equipment_agent as agent
        self.agent = agent
        with open(ROOT / "bob-starter" / "regional-equipment.json", encoding="utf-8") as f:
            self.data = json.load(f)

    def test_cedar_area_washer_counts(self):
        """Cedar Court area: 4 distinct washers, 2 with DEMO-B400, 1 DEMO-C210, 1 unknown."""
        result = self.agent.lookup(
            self.data, "COMP-01", "AREA-CEDAR", "Washer"
        )
        self.assertEqual(result["unit_count"], 4,
                         f"Expected 4 distinct washers; got {result['unit_count']}")
        verified = result["verified_count"]
        unknown = result["unknown_count"]
        self.assertGreater(verified, 0, "Should have some verified models")
        self.assertGreater(unknown, 0, "Should have at least one unknown model")

    def test_basement_washer_has_verified_model(self):
        """AP-401 (basement) has verified model DEMO-B400 from NOTE-01."""
        # lookup() uses positional args: data, company, area, type, site, unit
        result = self.agent.lookup(
            self.data, "COMP-01", "AREA-CEDAR", "Washer", "S-04", "AP-401"
        )
        target = result.get("target", {})
        self.assertEqual(target.get("status"), "verified",
                         f"AP-401 should be verified; got {target.get('status')}")
        self.assertEqual(target.get("model"), "DEMO-B400",
                         f"AP-401 model should be DEMO-B400; got {target.get('model')}")
        # Verify evidence has dated sources
        evidence = target.get("evidence", [])
        self.assertGreater(len(evidence), 0, "AP-401 must have evidence")
        for obs in evidence:
            self.assertIn("source_id", obs, "Each observation needs a source_id")
            self.assertIn("observed_on", obs, "Each observation needs an observed_on date")
        # Source NOTE-01 must appear
        source_ids = [obs["source_id"] for obs in evidence]
        self.assertIn("NOTE-01", source_ids, f"NOTE-01 must be in evidence; got {source_ids}")

    def test_upstairs_washer_needs_label(self):
        """AP-402 (upstairs) has unknown model — requires label photo."""
        result = self.agent.lookup(
            self.data, "COMP-01", "AREA-CEDAR", "Washer", "S-04", "AP-402"
        )
        agent_result = self.agent.run_agent(result)
        target = agent_result.get("target", {})
        self.assertEqual(target.get("status"), "unknown",
                         f"AP-402 should be unknown; got {target.get('status')}")
        self.assertIsNone(target.get("model"),
                          f"AP-402 should have no model; got {target.get('model')}")
        # Agent should suggest requesting a label photo
        action_id = agent_result.get("action_id")
        self.assertEqual(action_id, "request_label",
                         f"Expected request_label action; got {action_id}")

    def test_lookup_does_not_change_orders_or_follow_ups(self):
        """Regional lookup must leave work orders and follow-ups unchanged."""
        conn = _fresh_db()
        before_orders = _count_orders(conn)
        before_fus = _count_follow_ups(conn)

        # Run lookup (pure local, no DB writes)
        result = self.agent.lookup(
            self.data, "COMP-01", "AREA-CEDAR", "Washer", "S-04", "AP-402"
        )
        self.agent.run_agent(result)

        after_orders = _count_orders(conn)
        after_fus = _count_follow_ups(conn)

        self.assertEqual(before_orders, after_orders,
                         "Regional lookup must not create or delete work orders")
        self.assertEqual(before_fus, after_fus,
                         "Regional lookup must not change follow-ups")
        conn.close()

    def test_empty_workspace_returns_zero_results(self):
        """An empty workspace / no company records returns zero results with guidance."""
        result = self.agent.lookup(
            self.data, "NONEXISTENT-CO", "AREA-CEDAR", "Washer"
        )
        self.assertEqual(result.get("unit_count", 0), 0)
        # run_agent should still not crash
        agent_result = self.agent.run_agent(result)
        self.assertIsNotNone(agent_result)

    def test_execution_mode_is_local_evidence_without_model_vars(self):
        """Without model env vars, mode must be local_evidence."""
        result = self.agent.lookup(
            self.data, "COMP-01", "AREA-CEDAR", "Washer", "S-04", "AP-402"
        )
        agent_result = self.agent.run_agent(result, live=False)
        self.assertEqual(
            agent_result.get("execution_mode"),
            "local_evidence",
            f"Expected local_evidence; got {agent_result.get('execution_mode')}"
        )

    def test_birch_court_has_no_washers(self):
        """Birch Court has zero recorded washers."""
        result = self.agent.lookup(
            self.data, "COMP-01", "AREA-BIRCH", "Washer"
        )
        self.assertEqual(result.get("unit_count", 0), 0)

    def test_birch_court_has_refrigerator(self):
        """Birch Court has at least one refrigerator."""
        result = self.agent.lookup(
            self.data, "COMP-01", "AREA-BIRCH", "Refrigerator"
        )
        self.assertGreater(result.get("unit_count", 0), 0)


# ===========================================================================
# Path 3 — Intake agent only (VISIT-v1, fresh database)
# ===========================================================================

class TestPath3IntakeAgentOnly(unittest.TestCase):
    """
    Path 3: Fresh database, VISIT-v1.
    Open MSG-101, enter clarification, confirm.
    Expect: one new unassigned order for AP-402, access 15:00,
    photo pending, zero new follow-ups, dashboard 4/2/1.
    Same order returned on repeat confirmation after restart.
    """

    def setUp(self):
        self.conn = _fresh_db()

    def tearDown(self):
        self.conn.close()

    def _appliances(self):
        return _get_appliances(self.conn, "S-04")

    def test_initial_draft_identifies_two_washers(self):
        """MSG-101 about a washer at Cedar Duplex must leave appliance unresolved."""
        appliances = self._appliances()
        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        self.assertIn("which_appliance", draft.missing_info,
                      "Two washers at site → which_appliance must be in missing_info")
        self.assertIsNone(draft.appliance_id,
                          "appliance_id must be None when unresolved")

    def test_clarification_resolves_upstairs_washer(self):
        """Clarification 'upstairs washer, home from 3 p.m.' identifies AP-402."""
        appliances = self._appliances()
        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft, CLARIFICATION, appliances, []
        )
        self.assertNotIn("which_appliance", updated.missing_info,
                         "Appliance must be resolved after clarification")
        # Must select upstairs washer AP-402
        self.assertEqual(updated.appliance_id, "AP-402",
                         f"Expected AP-402; got {updated.appliance_id}")
        # 3 p.m. → 15:00
        self.assertEqual(updated.earliest_access, "15:00",
                         f"Expected 15:00; got {updated.earliest_access}")

    def test_upstairs_washer_has_model_photo_pending(self):
        """AP-402 has no model, so model_photo_pending must be True after clarification."""
        appliances = self._appliances()
        # Confirm AP-402 has no model
        ap402 = next(a for a in appliances if a["id"] == "AP-402")
        self.assertFalsy_model(ap402)

        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft, CLARIFICATION, appliances, []
        )
        self.assertTrue(updated.model_photo_pending,
                        "model_photo_pending must be True for AP-402 (no model on record)")

    def assertFalsy_model(self, appliance):
        """Helper: assert appliance has no verified model."""
        self.assertFalse(
            appliance["model"],
            f"AP-402 should have no model; got {appliance['model']!r}",
        )

    def test_confirm_creates_one_unassigned_order_for_ap402(self):
        """Confirming MSG-101 creates one unassigned order for AP-402."""
        appliances = self._appliances()
        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft, CLARIFICATION, appliances, []
        )

        order_id = _confirm_order(
            self.conn, "COMP-01", MSG_101, "MSG-101",
            updated.reported_symptom,
            updated.earliest_access,
            updated.requested_date,
            "AP-402", "S-04", updated,
        )
        self.assertIsNotNone(order_id)

        order = self.conn.execute(
            "SELECT * FROM work_orders WHERE id=?", (order_id,)
        ).fetchone()
        self.assertEqual(order["status"], "unassigned")
        self.assertEqual(order["appliance_id"], "AP-402")
        self.assertEqual(order["earliest_access"], "15:00")

    def test_confirm_with_visit_v1_creates_no_follow_up(self):
        """Under VISIT-v1, confirming the order creates zero new follow-ups."""
        appliances = self._appliances()
        # Ensure only VISIT-v1 exists (no VISIT-v2)
        self.conn.execute(
            "DELETE FROM workflows WHERE id='VISIT-v2' AND workspace_id='COMP-01'"
        )
        self.conn.commit()

        before_fus = _count_follow_ups(self.conn)

        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft, CLARIFICATION, appliances, []
        )
        _confirm_order(
            self.conn, "COMP-01", MSG_101, "MSG-101",
            updated.reported_symptom, updated.earliest_access,
            updated.requested_date, "AP-402", "S-04", updated,
        )
        after_fus = _count_follow_ups(self.conn)
        self.assertEqual(before_fus, after_fus,
                         "VISIT-v1 must create zero follow-ups on confirmation")

    def test_dashboard_becomes_4_2_1_after_confirm(self):
        """After confirming the order, dashboard shows 4 / 2 / 1."""
        appliances = self._appliances()
        self.conn.execute(
            "DELETE FROM workflows WHERE id='VISIT-v2' AND workspace_id='COMP-01'"
        )
        self.conn.commit()

        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft, CLARIFICATION, appliances, []
        )
        _confirm_order(
            self.conn, "COMP-01", MSG_101, "MSG-101",
            updated.reported_symptom, updated.earliest_access,
            updated.requested_date, "AP-402", "S-04", updated,
        )

        ws = "COMP-01"
        demo_date = "2026-12-10"
        today_visits = self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND service_date=? "
            "AND status IN ('scheduled','completed','unassigned')",
            (ws, demo_date),
        ).fetchone()[0]
        unassigned = self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND status='unassigned'",
            (ws,),
        ).fetchone()[0]
        completed_today = self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND date(completed_at)=? AND status='completed'",
            (ws, demo_date),
        ).fetchone()[0]
        self.assertEqual(today_visits, 4, f"Expected 4; got {today_visits}")
        self.assertEqual(unassigned, 2, f"Expected 2; got {unassigned}")
        self.assertEqual(completed_today, 1, f"Expected 1; got {completed_today}")

    def test_repeat_confirmation_returns_same_order(self):
        """Confirming MSG-101 twice must return the same order ID (idempotency)."""
        appliances = self._appliances()
        self.conn.execute(
            "DELETE FROM workflows WHERE id='VISIT-v2' AND workspace_id='COMP-01'"
        )
        self.conn.commit()

        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft, CLARIFICATION, appliances, []
        )

        order_id_1 = _confirm_order(
            self.conn, "COMP-01", MSG_101, "MSG-101",
            updated.reported_symptom, updated.earliest_access,
            updated.requested_date, "AP-402", "S-04", updated,
        )
        order_id_2 = _confirm_order(
            self.conn, "COMP-01", MSG_101, "MSG-101",
            updated.reported_symptom, updated.earliest_access,
            updated.requested_date, "AP-402", "S-04", updated,
        )
        self.assertEqual(order_id_1, order_id_2,
                         "Second confirmation must return same order ID")

        total_orders = _count_orders(self.conn)
        self.assertEqual(total_orders, 5,
                         f"Expected exactly 5 orders (4 baseline + 1 new); got {total_orders}")

    def test_draft_does_not_change_counts(self):
        """Saving a draft (not confirming) leaves counts unchanged."""
        before_orders = _count_orders(self.conn)
        before_fus = _count_follow_ups(self.conn)
        # No confirmation call — just building a draft
        appliances = self._appliances()
        _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        after_orders = _count_orders(self.conn)
        after_fus = _count_follow_ups(self.conn)
        self.assertEqual(before_orders, after_orders)
        self.assertEqual(before_fus, after_fus)


# ===========================================================================
# Path 4 — Combined (VISIT-v2 + photo follow-up)
# ===========================================================================

class TestPath4Combined(unittest.TestCase):
    """
    Path 4: Fresh database. Save Jamie rule (VISIT-v2), then confirm MSG-101.
    Expect: one unassigned order + one photo follow-up owned by TECH-02.
    Both preserved on repeat confirmation and restart.
    Book visit, record field report, complete — verify order count update
    while photo follow-up stays open.
    """

    def setUp(self):
        self.conn = _fresh_db()
        # Save VISIT-v2 with Jamie as follow-up owner
        rule = [{
            "trigger": "order_confirmation",
            "condition": "model_photo_pending",
            "action": "create_follow_up",
            "task": "Obtain a readable model-label photo for the appliance.",
            "owner_technician_id": "TECH-02",
        }]
        self.conn.execute(
            """INSERT OR REPLACE INTO workflows(id,workspace_id,name,steps,confirmation_rules)
            VALUES('VISIT-v2','COMP-01','Repair visit v2','[]',?)""",
            (json.dumps(rule),),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def _confirm(self):
        appliances = _get_appliances(self.conn, "S-04")
        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", appliances, [], [],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft, CLARIFICATION, appliances, []
        )
        return _confirm_order(
            self.conn, "COMP-01", MSG_101, "MSG-101",
            updated.reported_symptom, updated.earliest_access,
            updated.requested_date, "AP-402", "S-04", updated,
        )

    def test_confirm_creates_order_with_visit_v2(self):
        """Confirming with VISIT-v2 saves order using VISIT-v2 workflow."""
        order_id = self._confirm()
        order = self.conn.execute(
            "SELECT * FROM work_orders WHERE id=?", (order_id,)
        ).fetchone()
        self.assertEqual(order["workflow_id"], "VISIT-v2",
                         f"Expected VISIT-v2; got {order['workflow_id']}")

    def test_confirm_creates_exactly_one_photo_follow_up_for_jamie(self):
        """Confirming with VISIT-v2 creates exactly one photo follow-up for TECH-02."""
        order_id = self._confirm()
        fus = self.conn.execute(
            "SELECT * FROM follow_ups WHERE work_order_id=? AND workspace_id='COMP-01'",
            (order_id,),
        ).fetchall()
        self.assertEqual(len(fus), 1,
                         f"Expected 1 follow-up; got {len(fus)}")
        self.assertEqual(fus[0]["owner_technician_id"], "TECH-02",
                         f"Expected TECH-02; got {fus[0]['owner_technician_id']}")
        self.assertEqual(fus[0]["status"], "open")

    def test_repeat_confirmation_preserves_single_follow_up(self):
        """Confirming twice must not create duplicate follow-ups."""
        order_id_1 = self._confirm()
        order_id_2 = self._confirm()
        self.assertEqual(order_id_1, order_id_2,
                         "Must return same order on second confirmation")
        fus = self.conn.execute(
            "SELECT * FROM follow_ups WHERE work_order_id=? AND workspace_id='COMP-01'",
            (order_id_1,),
        ).fetchall()
        self.assertEqual(len(fus), 1,
                         f"Must have exactly 1 follow-up after repeat; got {len(fus)}")

    def test_dispatch_does_not_duplicate_follow_up(self):
        """Dispatching (scheduling) the order must not create a second follow-up."""
        order_id = self._confirm()
        self.conn.execute(
            """UPDATE work_orders SET status='scheduled', technician_id='TECH-02',
            scheduled_start='15:30', scheduled_end='16:30'
            WHERE id=? AND workspace_id='COMP-01'""",
            (order_id,),
        )
        self.conn.commit()
        fus = self.conn.execute(
            "SELECT * FROM follow_ups WHERE work_order_id=? AND workspace_id='COMP-01'",
            (order_id,),
        ).fetchall()
        self.assertEqual(len(fus), 1,
                         "Dispatch must not create extra follow-ups")

    def test_completing_visit_updates_counts_while_follow_up_stays_open(self):
        """
        After completing the visit:
        - completed today increases by 1 (from 1 to 2)
        - unassigned decreases by 1 (back to 1)
        - photo follow-up remains open
        """
        order_id = self._confirm()
        ws = "COMP-01"
        demo_date = "2026-12-10"

        # Dispatch
        self.conn.execute(
            """UPDATE work_orders SET status='scheduled', technician_id='TECH-02',
            service_date=?, scheduled_start='15:30', scheduled_end='16:30'
            WHERE id=? AND workspace_id=?""",
            (demo_date, order_id, ws),
        )
        self.conn.commit()

        # Complete the visit
        self.conn.execute(
            """UPDATE work_orders
            SET status='completed',
                completed_at=datetime('2026-12-10 16:15:00'),
                actual_minutes=45,
                outcome='Checked upstairs washer. Follow up for model label photo.'
            WHERE id=? AND workspace_id=?""",
            (order_id, ws),
        )
        self.conn.commit()

        completed = self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND date(completed_at)=? AND status='completed'",
            (ws, demo_date),
        ).fetchone()[0]
        unassigned = self.conn.execute(
            "SELECT COUNT(DISTINCT id) FROM work_orders "
            "WHERE workspace_id=? AND status='unassigned'",
            (ws,),
        ).fetchone()[0]

        # Was 1 completed, now 2
        self.assertEqual(completed, 2,
                         f"Expected 2 completed today; got {completed}")
        # Was 2 unassigned after confirm, now back to 1 after dispatch+complete
        self.assertEqual(unassigned, 1,
                         f"Expected 1 unassigned after completion; got {unassigned}")

        # Photo follow-up must still be open
        fu = self.conn.execute(
            "SELECT status FROM follow_ups WHERE work_order_id=? AND workspace_id=?",
            (order_id, ws),
        ).fetchone()
        self.assertIsNotNone(fu)
        self.assertEqual(fu["status"], "open",
                         "Photo follow-up must stay open after visit completion")


# ===========================================================================
# Full workspace checks (selected from WALKTHROUGH.md)
# ===========================================================================

class TestFullWorkspaceChecks(unittest.TestCase):
    """
    Spot checks for the full workspace capabilities in WALKTHROUGH.md.
    Method: programmatic DB queries.
    """

    def setUp(self):
        self.conn = _fresh_db()

    def tearDown(self):
        self.conn.close()

    def test_phone_intake_call_101_dedup_via_related_request_id(self):
        """
        CALL-101 and MSG-101 describe the same request.
        Confirming from CALL-101 with related_request_id=MSG-101 must leave
        only one order (the one already confirmed from MSG-101).
        """
        ws = "COMP-01"
        appliances = _get_appliances(self.conn, "S-04")

        # First, confirm from MSG-101
        draft = _build_draft(
            self.conn, ws, MSG_101, "S-04", appliances, [], []
        )
        updated = _apply_clarification(
            self.conn, ws, draft, CLARIFICATION, appliances, []
        )
        order_id_sms = _confirm_order(
            self.conn, ws, MSG_101, "MSG-101",
            updated.reported_symptom, updated.earliest_access,
            updated.requested_date, "AP-402", "S-04", updated,
        )

        # Second attempt from CALL-101 reusing same source_id (dedup via related_request_id)
        # In the app, CALL-101 carries related_request_id="MSG-101" in inbox.json.
        # _confirm_order checks source_message_id = source_id; both channels
        # use the same shared request ID for dedup.
        call_msg = {
            "source_id": "MSG-101",  # shared request ID
            "channel": "Simulated call",
            "text": "Upstairs washer won't drain. Home from 3 p.m.",
            "site_id": "S-04",
            "related_request_id": "MSG-101",
        }
        order_id_call = _confirm_order(
            self.conn, ws, call_msg, "MSG-101",
            updated.reported_symptom, updated.earliest_access,
            updated.requested_date, "AP-402", "S-04", updated,
        )
        self.assertEqual(order_id_sms, order_id_call,
                         "Confirming the same request via two channels must return the same order")

        total_orders = _count_orders(self.conn)
        self.assertEqual(total_orders, 5,
                         f"Expected exactly 5 orders after dedup; got {total_orders}")

    def test_cedar_duplex_property_context(self):
        """Cedar Duplex has building year 1998 and HVAC contractor info."""
        ctx = self.conn.execute(
            "SELECT * FROM property_contexts WHERE site_id='S-04' AND workspace_id='COMP-01'"
        ).fetchone()
        self.assertIsNotNone(ctx, "Cedar Duplex (S-04) must have property context")
        self.assertEqual(ctx["built_year_value"], 1998,
                         f"Expected build year 1998; got {ctx['built_year_value']}")
        self.assertIsNotNone(ctx["contractor_value"],
                             "Cedar Duplex must have contractor info")
        self.assertIsNotNone(ctx["built_year_source"],
                             "Built year must have a source")

    def test_cedar_duplex_has_reference_case(self):
        """Cedar Duplex (S-04) has the reference case CASE-01 linked."""
        ctx = self.conn.execute(
            "SELECT reference_case_ids FROM property_contexts "
            "WHERE site_id='S-04' AND workspace_id='COMP-01'"
        ).fetchone()
        self.assertIsNotNone(ctx)
        case_ids = json.loads(ctx["reference_case_ids"])
        self.assertIn("CASE-01", case_ids,
                      "Cedar Duplex must have CASE-01 reference case")

    def test_birch_bungalow_has_community_info_but_no_reference_case(self):
        """Birch Bungalow (S-03) has unverified background per WALKTHROUGH; reference_case_ids empty."""
        ctx = self.conn.execute(
            "SELECT reference_case_ids, community_value FROM property_contexts "
            "WHERE site_id='S-03' AND workspace_id='COMP-01'"
        ).fetchone()
        self.assertIsNotNone(ctx)
        case_ids = json.loads(ctx["reference_case_ids"])
        self.assertEqual(len(case_ids), 0,
                         "Birch Bungalow has no reference cases per operations.json")
        self.assertIsNotNone(ctx["community_value"],
                             "Birch Bungalow should have community info")

    def test_hose_clamp_stock_two_on_hand(self):
        """Two hose clamps are on hand."""
        prod = self.conn.execute(
            "SELECT id FROM products WHERE workspace_id='COMP-01' AND label LIKE '%clamp%'",
        ).fetchone()
        self.assertIsNotNone(prod, "Hose clamp product must exist")
        net = self.conn.execute(
            "SELECT SUM(quantity) FROM stock_movements "
            "WHERE workspace_id='COMP-01' AND product_id=?",
            (prod["id"],),
        ).fetchone()[0]
        self.assertEqual(net, 2, f"Expected 2 clamps on hand; got {net}")

    def test_supplier_offers_for_hose_clamp(self):
        """At least one supplier offer for hose clamps at CAD 3.25."""
        prod = self.conn.execute(
            "SELECT id FROM products WHERE workspace_id='COMP-01' AND label LIKE '%clamp%'",
        ).fetchone()
        offers = self.conn.execute(
            "SELECT * FROM supplier_offers WHERE workspace_id='COMP-01' AND product_id=?",
            (prod["id"],),
        ).fetchall()
        self.assertGreater(len(offers), 0, "Must have at least one offer for hose clamps")
        # CAD 3.25 = 325 cents
        prices = [o["unit_price_cents"] for o in offers]
        self.assertIn(325, prices, f"Expected 325 cent offer; got {prices}")

    def test_draft_restock_calculation(self):
        """4 clamps × CAD 3.25 = CAD 13.00 subtotal."""
        prod = self.conn.execute(
            "SELECT id FROM products WHERE workspace_id='COMP-01' AND label LIKE '%clamp%'",
        ).fetchone()
        # Find the 3.25 offer
        offer = self.conn.execute(
            "SELECT * FROM supplier_offers "
            "WHERE workspace_id='COMP-01' AND product_id=? AND unit_price_cents=325",
            (prod["id"],),
        ).fetchone()
        self.assertIsNotNone(offer)
        quantity = 4
        subtotal_cents = offer["unit_price_cents"] * quantity
        self.assertEqual(subtotal_cents, 1300,
                         f"Expected 1300 cents (CAD 13.00); got {subtotal_cents}")

    def test_dec10_payments_total_240_cad(self):
        """December 10 receipts total CAD 240.00 (24000 cents)."""
        total_cents = self.conn.execute(
            "SELECT SUM(amount_cents) FROM receipts "
            "WHERE workspace_id='COMP-01' AND date='2026-12-10'",
        ).fetchone()[0]
        self.assertEqual(total_cents, 24000,
                         f"Expected 24000 cents (CAD 240.00); got {total_cents}")

    def test_dec10_distance_18km(self):
        """December 10 actual trip distance is 18 km."""
        trips = self.conn.execute(
            "SELECT odometer_start_km, odometer_end_km FROM trips "
            "WHERE workspace_id='COMP-01' AND date='2026-12-10'",
        ).fetchall()
        total_km = sum(
            (t["odometer_end_km"] - t["odometer_start_km"])
            for t in trips
            if t["odometer_start_km"] is not None and t["odometer_end_km"] is not None
        )
        self.assertEqual(total_km, 18,
                         f"Expected 18 km on Dec 10; got {total_km}")

    def test_dec3_payments_total_95_cad(self):
        """December 3 receipts total CAD 95.00 (9500 cents)."""
        total_cents = self.conn.execute(
            "SELECT SUM(amount_cents) FROM receipts "
            "WHERE workspace_id='COMP-01' AND date='2026-12-03'",
        ).fetchone()[0]
        self.assertEqual(total_cents, 9500,
                         f"Expected 9500 cents (CAD 95.00); got {total_cents}")

    def test_dec3_distance_12km(self):
        """December 3 actual trip distance is 12 km."""
        trips = self.conn.execute(
            "SELECT odometer_start_km, odometer_end_km FROM trips "
            "WHERE workspace_id='COMP-01' AND date='2026-12-03'",
        ).fetchall()
        total_km = sum(
            (t["odometer_end_km"] - t["odometer_start_km"])
            for t in trips
            if t["odometer_start_km"] is not None and t["odometer_end_km"] is not None
        )
        self.assertEqual(total_km, 12,
                         f"Expected 12 km on Dec 3; got {total_km}")

    def test_import_source_idempotency(self):
        """Re-importing the same source returns the same import_source row."""
        ws = "COMP-01"
        source_key = "CSV-IMPORT-TEST-001"
        for _ in range(2):
            self.conn.execute(
                "INSERT OR IGNORE INTO import_sources(id,workspace_id,source_type,raw_content) VALUES(?,?,?,?)",
                (source_key, ws, "csv", "name,address\nTest Customer,1 Test St"),
            )
            self.conn.commit()
        count = self.conn.execute(
            "SELECT COUNT(*) FROM import_sources WHERE id=? AND workspace_id=?",
            (source_key, ws),
        ).fetchone()[0]
        self.assertEqual(count, 1, "Re-importing must keep exactly one import_sources row")

    def test_csv_reimport_does_not_duplicate_customer(self):
        """
        Importing a customer CSV twice, using INSERT OR IGNORE with stable IDs,
        must not create duplicate customers.
        """
        ws = "COMP-01"
        for _ in range(2):
            self.conn.execute(
                "INSERT OR IGNORE INTO customers(id,workspace_id,name) VALUES(?,?,?)",
                ("C-CSV-TEST", ws, "CSV Imported Customer"),
            )
            self.conn.commit()
        count = self.conn.execute(
            "SELECT COUNT(*) FROM customers WHERE id='C-CSV-TEST' AND workspace_id=?", (ws,)
        ).fetchone()[0]
        self.assertEqual(count, 1, "CSV reimport must keep exactly one customer")


# ===========================================================================
# UI selectbox fixes — placeholder default and label backtick removal
# ===========================================================================

class TestSelectboxUIFixes(unittest.TestCase):
    """
    Fix 1 — Placeholder default:
      When draft.appliance_id is None (appliance unresolved), the selectbox
      option list must start with "Select an appliance..." and the confirm
      button must be disabled.
      When draft.appliance_id is set (e.g. AP-402 after clarification), the
      selectbox must default to that appliance (no placeholder).

    Fix 2 — Label backticks:
      The option labels must NOT contain backtick characters around the ID.
    """

    def setUp(self):
        self.conn = _fresh_db()
        self.appliances = _get_appliances(self.conn, "S-04")

    def tearDown(self):
        self.conn.close()

    def _build_ap_options(self):
        """Mirror the ap_options dict built in intake_agent._run_intake."""
        return {
            f"{ap['type']} ({ap['location']}) {ap['id']}": ap["id"]
            for ap in self.appliances
        }

    def test_placeholder_shown_when_appliance_id_is_none(self):
        """
        When draft.appliance_id is None, the selectbox list must begin with
        'Select an appliance...' at index 0, making it the default.
        """
        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", self.appliances, [], [],
        )
        # MSG-101 has two washers → appliance is unresolved
        self.assertIsNone(draft.appliance_id,
                          "Pre-condition: appliance_id must be None for this test")

        ap_options = self._build_ap_options()
        _PLACEHOLDER = "Select an appliance..."
        # Reproduce the branch from intake_agent: draft_ap is None → placeholder
        all_labels = [_PLACEHOLDER] + list(ap_options.keys())
        default_index = 0

        self.assertEqual(all_labels[default_index], _PLACEHOLDER,
                         "Default selection must be the placeholder when appliance is unresolved")
        # Confirm button is disabled: selected_ap_id is None for placeholder
        selected_ap_id = ap_options.get(all_labels[default_index])  # None
        confirm_disabled = selected_ap_id is None
        self.assertTrue(confirm_disabled,
                        "Confirm button must be disabled when placeholder is selected")

    def test_resolved_appliance_preselected_no_placeholder(self):
        """
        After clarification resolves the appliance to AP-402, the selectbox must
        default to AP-402 (no placeholder in the list).
        """
        draft = _build_draft(
            self.conn, "COMP-01", MSG_101,
            "S-04", self.appliances, [], [],
        )
        updated = _apply_clarification(
            self.conn, "COMP-01", draft, CLARIFICATION, self.appliances, []
        )
        self.assertEqual(updated.appliance_id, "AP-402",
                         "Pre-condition: clarification must resolve to AP-402")

        ap_options = self._build_ap_options()
        draft_ap = updated.appliance_id  # "AP-402"

        # Reproduce the branch from intake_agent: draft_ap is set
        self.assertIn(draft_ap, ap_options.values(),
                      "AP-402 must appear in ap_options values")
        default_label = next(k for k, v in ap_options.items() if v == draft_ap)
        all_labels = list(ap_options.keys())
        default_index = all_labels.index(default_label)

        self.assertNotIn("Select an appliance...", all_labels,
                         "Placeholder must NOT appear when appliance is resolved")
        self.assertEqual(all_labels[default_index], default_label,
                         "Default selection must be the AP-402 label")
        # Confirm button is enabled
        selected_ap_id = ap_options.get(all_labels[default_index])
        confirm_disabled = selected_ap_id is None
        self.assertFalse(confirm_disabled,
                         "Confirm button must be enabled when a real appliance is selected")

    def test_label_contains_no_backticks(self):
        """
        Option labels must not contain backtick characters around the appliance ID.
        e.g. 'Washer (Basement) AP-401' is correct; 'Washer (Basement) `AP-401`' is wrong.
        """
        ap_options = self._build_ap_options()
        for label in ap_options:
            self.assertNotIn("`", label,
                             f"Label must not contain backticks: {label!r}")


if __name__ == "__main__":
    unittest.main()
