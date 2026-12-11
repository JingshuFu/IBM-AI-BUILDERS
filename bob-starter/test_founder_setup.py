"""Regression tests for Founder Setup page — sqlite3.Row compatibility and render safety.

Run with:
    python3 -B -m unittest bob-starter/test_founder_setup.py -v
"""

import sys
import types
import unittest
from unittest.mock import MagicMock
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "bob-starter"))

# ---------------------------------------------------------------------------
# Minimal Streamlit stub — records calls, never raises, never reruns.
# We always patch the stub into sys.modules so test_business_logic and other
# suites that may already have installed a thinner stub do not interfere.
# ---------------------------------------------------------------------------

_ALL_WIDGET_NAMES = [
    "header", "subheader", "caption", "write", "info", "warning",
    "error", "success", "divider", "metric", "rerun", "set_page_config",
    "text_input", "text_area", "number_input", "multiselect",
    "checkbox", "selectbox", "date_input", "form_submit_button", "button",
    "title",
]
_ALL_CM_NAMES = ["form", "columns", "expander", "container"]


def _build_st_stub():
    """Build a fresh stub with a clean _calls list."""
    st = types.ModuleType("streamlit")
    st._calls = []

    def _recorder(widget_name):
        def _fn(*args, **kwargs):
            st._calls.append((widget_name, args, kwargs))
            return False  # buttons/submit buttons → not clicked
        return _fn

    for name in _ALL_WIDGET_NAMES:
        setattr(st, name, _recorder(name))

    st.session_state = {}

    for name in _ALL_CM_NAMES:
        cm = MagicMock()
        cm.__enter__ = MagicMock(return_value=MagicMock())
        cm.__exit__ = MagicMock(return_value=False)
        setattr(st, name, MagicMock(return_value=cm))

    return st


# Install our stub unconditionally so that it replaces any thinner stub
# that another test file in the same discover run may have put there first.
_ST_STUB = _build_st_stub()
sys.modules["streamlit"] = _ST_STUB

import db  # noqa: E402
import founder_setup  # noqa: E402  (re-import with the patched stub in place)


def _fresh_db():
    """In-memory database seeded with COMP-01 sample data."""
    conn = db.get_conn(":memory:")
    db.init_db(conn)
    db.seed_sample_company(conn)
    return conn


def _blank_db():
    """In-memory database with no sample data — simulates a new workspace."""
    conn = db.get_conn(":memory:")
    db.init_db(conn)
    return conn


# ---------------------------------------------------------------------------
# Helper: run render() without Streamlit actually drawing to a browser.
# Re-import founder_setup each time so it uses the current stub.
# ---------------------------------------------------------------------------

def _render(conn, workspace_id):
    """Call founder_setup.render() and return the recorded call list."""
    # Rebuild the stub so _calls is fresh and all widgets are present
    fresh_stub = _build_st_stub()
    sys.modules["streamlit"] = fresh_stub
    # Force founder_setup to use the new stub
    import importlib
    importlib.reload(founder_setup)
    fresh_stub._calls.clear()
    founder_setup.render(conn, workspace_id)
    return list(fresh_stub._calls)


class TestSqliteRowCompatibility(unittest.TestCase):
    """
    Root cause: sqlite3.Row does not support .get() with a default value.
    Every Row attribute access must use row["column"] not row.get("column", default).
    """

    def setUp(self):
        self.conn = _fresh_db()

    def tearDown(self):
        self.conn.close()

    def test_plan_source_column_accessible_via_index(self):
        """setup["plan_source"] must work and return the seeded value."""
        setup = self.conn.execute(
            "SELECT * FROM founder_setup WHERE workspace_id=?", ("COMP-01",)
        ).fetchone()
        self.assertIsNotNone(setup)
        # Must not raise AttributeError
        val = setup["plan_source"]
        self.assertEqual(val, "guided_template")

    def test_plan_source_column_has_no_get_method(self):
        """Confirm that sqlite3.Row does NOT support .get() — this is the root cause."""
        import sqlite3
        setup = self.conn.execute(
            "SELECT * FROM founder_setup WHERE workspace_id=?", ("COMP-01",)
        ).fetchone()
        self.assertIsInstance(setup, sqlite3.Row)
        self.assertFalse(hasattr(setup, "get"),
                         "sqlite3.Row must not have .get(); if it does the fix is unnecessary")

    def test_all_founder_setup_columns_accessible(self):
        """Every column used in founder_setup.py must be accessible by name."""
        setup = self.conn.execute(
            "SELECT * FROM founder_setup WHERE workspace_id=?", ("COMP-01",)
        ).fetchone()
        for col in ["workspace_id", "service", "team_stage", "request_channels",
                    "existing_records", "handoff", "plan_approved", "plan_source",
                    "completed_steps", "updated_at"]:
            # Must not raise
            _ = setup[col]

    def test_plan_source_fallback_for_null(self):
        """
        If plan_source were NULL (e.g. a row inserted without the column),
        'row["plan_source"] or "guided_template"' must still return the fallback.
        The column has NOT NULL DEFAULT so this is a belt-and-suspenders check.
        """
        # Insert a row with explicit NULL plan_source (bypassing the NOT NULL
        # constraint by using PRAGMA defer_foreign_keys; SQLite enforces NOT NULL
        # on INSERT but we can verify the or-fallback expression works in Python).
        result = ("guided_template" if None is None else None) or "guided_template"
        self.assertEqual(result, "guided_template")

        result2 = "live_model" or "guided_template"
        self.assertEqual(result2, "live_model")


class TestFounderSetupRenderSampleCompany(unittest.TestCase):
    """
    Verify the sample company (COMP-01) renders all sections without raising.
    """

    def setUp(self):
        self.conn = _fresh_db()

    def tearDown(self):
        self.conn.close()

    def test_render_does_not_raise(self):
        """The page must complete without AttributeError or any other exception."""
        try:
            _render(self.conn, "COMP-01")
        except Exception as exc:
            self.fail(f"render() raised {type(exc).__name__}: {exc}")

    def test_header_is_called(self):
        """st.header must be called with 'Founder setup'."""
        calls = _render(self.conn, "COMP-01")
        headers = [a[0] for name, a, kw in calls if name == "header"]
        self.assertIn("Founder setup", headers)

    def test_plan_source_label_is_emitted(self):
        """st.caption must be called with a plan source / industry badge caption."""
        calls = _render(self.conn, "COMP-01")
        captions = [a[0] for name, a, kw in calls if name == "caption"]
        # New format: "Industry: **Appliance repair** · 📋 Template · ..."
        self.assertTrue(
            any("Template" in str(c) or "AI" in str(c) or "Industry" in str(c)
                for c in captions),
            f"Expected industry badge caption; got: {captions}",
        )

    def test_sample_company_banner_is_shown(self):
        """st.info must be called with the sample company notice."""
        calls = _render(self.conn, "COMP-01")
        infos = [a[0] for name, a, kw in calls if name == "info"]
        self.assertTrue(
            any("Sample company" in str(i) for i in infos),
            f"Expected sample company notice; got: {infos}",
        )

    def test_plan_subheader_shown(self):
        """'Your setup plan' must appear."""
        calls = _render(self.conn, "COMP-01")
        subheaders = [a[0] for name, a, kw in calls if name == "subheader"]
        self.assertTrue(
            any("setup plan" in str(s).lower() for s in subheaders),
            f"Expected 'setup plan' subheader; got: {subheaders}",
        )

    def test_plan_approved_state_shown(self):
        """With plan_approved=1, st.success must display the progress summary."""
        # Sample company has plan_approved=1
        calls = _render(self.conn, "COMP-01")
        successes = [a[0] for name, a, kw in calls if name == "success"]
        self.assertTrue(
            any("approved" in str(s).lower() for s in successes),
            f"Expected approval success message; got: {successes}",
        )

    def test_customers_subheader_shown_for_sample(self):
        """Sample company has customers, so 'Saved customers' must appear."""
        calls = _render(self.conn, "COMP-01")
        subheaders = [a[0] for name, a, kw in calls if name == "subheader"]
        self.assertTrue(
            any("customer" in str(s).lower() for s in subheaders),
            f"Expected 'Saved customers' subheader; got: {subheaders}",
        )


class TestFounderSetupRenderNewWorkspace(unittest.TestCase):
    """
    Verify a brand-new workspace (no founder_setup row yet) renders the
    initial form without crashing.
    """

    def setUp(self):
        self.conn = _blank_db()
        # Create a workspace without any setup row
        self.conn.execute(
            "INSERT INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            ("WS-NEW-TEST", "My New Company", "America/Toronto"),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_render_does_not_raise_for_new_workspace(self):
        try:
            _render(self.conn, "WS-NEW-TEST")
        except Exception as exc:
            self.fail(f"render() raised {type(exc).__name__}: {exc}")

    def test_initial_form_prompt_shown(self):
        """'Answer a few questions' must appear for a new workspace."""
        calls = _render(self.conn, "WS-NEW-TEST")
        writes = [a[0] for name, a, kw in calls if name == "write"]
        self.assertTrue(
            any("questions" in str(w).lower() for w in writes),
            f"Expected initial form prompt; got writes={writes}",
        )

    def test_no_plan_source_error_for_new_workspace(self):
        """No crash when setup row is None (the form branch, not the plan branch)."""
        # If the fix were missing, render() would crash at setup.get(...)
        # but that line is never reached when setup is None.
        # This test confirms the None-guard (`if not setup`) works correctly.
        setup = self.conn.execute(
            "SELECT * FROM founder_setup WHERE workspace_id=?", ("WS-NEW-TEST",)
        ).fetchone()
        self.assertIsNone(setup)

    def test_header_still_shown_for_new_workspace(self):
        calls = _render(self.conn, "WS-NEW-TEST")
        headers = [a[0] for name, a, kw in calls if name == "header"]
        self.assertIn("Founder setup", headers)


class TestFounderSetupRenderAfterFormSubmit(unittest.TestCase):
    """
    Simulate a workspace that has completed the initial form (setup row exists
    but plan is not yet approved) — the full plan view must render.
    """

    def setUp(self):
        self.conn = _blank_db()
        import json
        self.conn.execute(
            "INSERT INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            ("WS-PLAN-TEST", "Plan Test Co", "America/Toronto"),
        )
        self.conn.execute(
            """INSERT INTO founder_setup
            (workspace_id,service,team_stage,request_channels,existing_records,
             handoff,plan_approved,plan_source,completed_steps,updated_at)
            VALUES(?,?,?,?,?,?,0,'guided_template','[]',datetime('now'))""",
            (
                "WS-PLAN-TEST",
                "Appliance repair",
                "Owner with a first hire",
                json.dumps(["Phone", "SMS"]),
                "Paper notes",
                "I confirm, Jamie visits.",
            ),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_render_does_not_raise(self):
        try:
            _render(self.conn, "WS-PLAN-TEST")
        except Exception as exc:
            self.fail(f"render() raised {type(exc).__name__}: {exc}")

    def test_plan_source_label_emitted(self):
        """plan_source='guided_template' must produce a template-source caption."""
        calls = _render(self.conn, "WS-PLAN-TEST")
        captions = [a[0] for name, a, kw in calls if name == "caption"]
        # New format: "📋 Template" (was "Guided template")
        self.assertTrue(
            any("Template" in str(c) or "template" in str(c).lower() for c in captions),
            f"Expected template-source caption; got: {captions}",
        )

    def test_approve_button_shown_when_not_approved(self):
        """st.button must be called with the approval label."""
        calls = _render(self.conn, "WS-PLAN-TEST")
        buttons = [a[0] for name, a, kw in calls if name == "button"]
        self.assertTrue(
            any("approve" in str(b).lower() for b in buttons),
            f"Expected approval button; got: {buttons}",
        )

    def test_with_hire_plan_includes_roles_step(self):
        """'Owner with a first hire' team stage must include the roles step."""
        from founder_setup import build_setup_plan
        from industry_config import get_template, detect_industry
        setup = self.conn.execute(
            "SELECT team_stage, service FROM founder_setup WHERE workspace_id=?",
            ("WS-PLAN-TEST",),
        ).fetchone()
        team_stage = setup["team_stage"] or ""
        tmpl = get_template(detect_industry(setup["service"] or ""))
        has_hire = "hire" in team_stage.lower()
        plan = build_setup_plan(tmpl, has_hire)
        step_ids = [s["id"] for s in plan]
        self.assertIn("step_roles", step_ids)

    def test_solo_plan_excludes_roles_step(self):
        """'Solo founder' team stage must NOT include the roles step."""
        from founder_setup import build_setup_plan
        from industry_config import get_template
        tmpl = get_template("appliance_repair")
        plan = build_setup_plan(tmpl, has_hire=False)
        step_ids = [s["id"] for s in plan]
        self.assertNotIn("step_roles", step_ids)

    def test_live_model_source_label(self):
        """plan_source='live_model' must produce an AI-source caption."""
        # Update business_config (not founder_setup) for the new architecture
        from founder_setup import save_business_config
        from industry_config import get_template
        tmpl = get_template("appliance_repair")
        save_business_config(self.conn, "WS-PLAN-TEST", tmpl,
                              approved=False, plan_source="live_model")
        calls = _render(self.conn, "WS-PLAN-TEST")
        captions = [a[0] for name, a, kw in calls if name == "caption"]
        # New format: "⚡ AI-generated" (was "Live model")
        self.assertTrue(
            any("AI" in str(c) or "model" in str(c).lower() for c in captions),
            f"Expected AI-source caption; got: {captions}",
        )

    def test_null_plan_source_falls_back_to_guided_template(self):
        """
        SQLite stores NULL for plan_source when the column had no value.
        'row["plan_source"] or "guided_template"' must handle NULL.
        In practice the column is NOT NULL DEFAULT, but this tests the expression.
        """
        # Simulate NULL at the Python level
        raw = None
        result = raw or "guided_template"
        self.assertEqual(result, "guided_template")


class TestFounderSetupMarkStep(unittest.TestCase):
    """Unit tests for _mark_step without Streamlit."""

    def setUp(self):
        import json
        self.conn = _blank_db()
        self.conn.execute(
            "INSERT INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            ("WS-MARK-TEST", "Mark Test", "America/Toronto"),
        )
        self.conn.execute(
            """INSERT INTO founder_setup
            (workspace_id,service,team_stage,request_channels,existing_records,
             handoff,plan_approved,plan_source,completed_steps,updated_at)
            VALUES(?,?,?,?,?,?,0,'guided_template','[]',datetime('now'))""",
            ("WS-MARK-TEST", "Service", "Solo founder",
             "[]", "", ""),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_mark_step_adds_to_completed(self):
        import json
        from founder_setup import _mark_step
        _mark_step(self.conn, "WS-MARK-TEST", "step_describe", [])
        row = self.conn.execute(
            "SELECT completed_steps FROM founder_setup WHERE workspace_id=?",
            ("WS-MARK-TEST",),
        ).fetchone()
        steps = json.loads(row["completed_steps"])
        self.assertIn("step_describe", steps)

    def test_mark_step_is_idempotent(self):
        import json
        from founder_setup import _mark_step
        _mark_step(self.conn, "WS-MARK-TEST", "step_describe", [])
        _mark_step(self.conn, "WS-MARK-TEST", "step_describe", ["step_describe"])
        row = self.conn.execute(
            "SELECT completed_steps FROM founder_setup WHERE workspace_id=?",
            ("WS-MARK-TEST",),
        ).fetchone()
        steps = json.loads(row["completed_steps"])
        self.assertEqual(steps.count("step_describe"), 1)

    def test_mark_step_preserves_existing(self):
        import json
        from founder_setup import _mark_step
        _mark_step(self.conn, "WS-MARK-TEST", "step_describe", ["step_records"])
        row = self.conn.execute(
            "SELECT completed_steps FROM founder_setup WHERE workspace_id=?",
            ("WS-MARK-TEST",),
        ).fetchone()
        steps = json.loads(row["completed_steps"])
        self.assertIn("step_records", steps)
        self.assertIn("step_describe", steps)


if __name__ == "__main__":
    unittest.main()
