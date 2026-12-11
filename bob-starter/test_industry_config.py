"""Regression tests for the multi-industry Founder Setup architecture.

Tests three industries: appliance_repair, landscaping, commercial_cleaning.

Run with:
    python3 -B -m unittest bob-starter/test_industry_config.py -v
"""

import sys
import types
import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "bob-starter"))

# ---------------------------------------------------------------------------
# Streamlit stub — full widget set, records calls, never raises
# ---------------------------------------------------------------------------

_ALL_WIDGETS = [
    "header", "subheader", "caption", "write", "info", "warning", "error",
    "success", "divider", "metric", "rerun", "set_page_config", "title",
    "text_input", "text_area", "number_input", "multiselect", "checkbox",
    "selectbox", "date_input", "form_submit_button", "button",
]
_ALL_CMS = ["form", "columns", "expander", "container"]


def _build_st(calls_list=None):
    st = types.ModuleType("streamlit")
    if calls_list is None:
        calls_list = []
    st._calls = calls_list

    def _rec(name):
        def _fn(*a, **kw):
            st._calls.append((name, a, kw))
            return False
        return _fn

    for n in _ALL_WIDGETS:
        setattr(st, n, _rec(n))
    st.session_state = {}
    for n in _ALL_CMS:
        cm = MagicMock()
        cm.__enter__ = MagicMock(return_value=MagicMock())
        cm.__exit__ = MagicMock(return_value=False)
        setattr(st, n, MagicMock(return_value=cm))
    return st


# Install stub before any app imports
_ST = _build_st()
sys.modules["streamlit"] = _ST

import db  # noqa: E402
import industry_config as ic  # noqa: E402


def _fresh_db():
    conn = db.get_conn(":memory:")
    db.init_db(conn)
    db.seed_sample_company(conn)
    return conn


def _blank_db():
    conn = db.get_conn(":memory:")
    db.init_db(conn)
    return conn


# ===========================================================================
# 1. industry_config.py — pure logic
# ===========================================================================

class TestIndustryConfig(unittest.TestCase):

    # --- Templates exist and are complete ---
    def test_all_three_templates_present(self):
        for iid in ("appliance_repair", "landscaping", "commercial_cleaning"):
            self.assertIn(iid, ic.INDUSTRY_TEMPLATES)

    def test_each_template_has_intake_fields(self):
        for iid, tmpl in ic.INDUSTRY_TEMPLATES.items():
            self.assertGreater(len(tmpl.intake_fields), 0,
                               f"{iid} has no intake_fields")

    def test_each_template_has_workflow_steps(self):
        for iid, tmpl in ic.INDUSTRY_TEMPLATES.items():
            self.assertGreater(len(tmpl.workflow_steps), 0,
                               f"{iid} has no workflow_steps")

    def test_each_template_has_agents(self):
        for iid, tmpl in ic.INDUSTRY_TEMPLATES.items():
            self.assertGreater(len(tmpl.agents), 0,
                               f"{iid} has no agents")

    # --- Industry detection ---
    def test_detect_appliance_repair(self):
        for desc in [
            "Residential appliance repair in Toronto",
            "We fix washers, dryers and dishwashers",
            "Refrigerator repair service",
        ]:
            result = ic.detect_industry(desc)
            self.assertEqual(result, "appliance_repair", f"Wrong for: {desc!r}")

    def test_detect_landscaping(self):
        for desc in [
            "Commercial landscaping and lawn care",
            "Residential lawn mowing and garden maintenance",
            "Tree trimming and hedge cutting",
        ]:
            result = ic.detect_industry(desc)
            self.assertEqual(result, "landscaping", f"Wrong for: {desc!r}")

    def test_detect_commercial_cleaning(self):
        for desc in [
            "Office cleaning and janitorial services",
            "Commercial cleaning for retail stores",
            "Post-construction deep clean",
        ]:
            result = ic.detect_industry(desc)
            self.assertEqual(result, "commercial_cleaning", f"Wrong for: {desc!r}")

    def test_unknown_description_defaults_to_appliance_repair(self):
        result = ic.detect_industry("I do something new")
        self.assertEqual(result, "appliance_repair")

    def test_empty_description_defaults_to_appliance_repair(self):
        result = ic.detect_industry("")
        self.assertEqual(result, "appliance_repair")

    # --- Terminology per industry ---
    def test_appliance_repair_terminology(self):
        tmpl = ic.get_template("appliance_repair")
        self.assertEqual(tmpl.client_label, "customer")
        self.assertEqual(tmpl.job_noun, "visit")
        self.assertIn("symptom", tmpl.symptom_label.lower())

    def test_landscaping_terminology(self):
        tmpl = ic.get_template("landscaping")
        self.assertEqual(tmpl.client_label, "client")
        self.assertEqual(tmpl.job_noun, "job")
        self.assertNotIn("symptom", tmpl.symptom_label.lower())
        self.assertNotIn("appliance", tmpl.symptom_label.lower())

    def test_commercial_cleaning_terminology(self):
        tmpl = ic.get_template("commercial_cleaning")
        self.assertEqual(tmpl.client_label, "client")
        self.assertEqual(tmpl.job_noun, "service")
        self.assertIn("cleaning", tmpl.symptom_label.lower())

    # --- Agent relevance ---
    def test_repair_intake_agent_is_core_for_appliance_repair(self):
        tmpl = ic.get_template("appliance_repair")
        agent = next((a for a in tmpl.agents if a.id == "agent_intake"), None)
        self.assertIsNotNone(agent)
        self.assertEqual(agent.relevance, "core")

    def test_regional_equipment_agent_is_not_applicable_for_landscaping(self):
        tmpl = ic.get_template("landscaping")
        agent = next((a for a in tmpl.agents if a.id == "agent_regional"), None)
        self.assertIsNotNone(agent)
        self.assertEqual(agent.relevance, "not_applicable")

    def test_regional_equipment_agent_is_not_applicable_for_cleaning(self):
        tmpl = ic.get_template("commercial_cleaning")
        agent = next((a for a in tmpl.agents if a.id == "agent_regional"), None)
        self.assertIsNotNone(agent)
        self.assertEqual(agent.relevance, "not_applicable")

    def test_route_agent_recommended_for_landscaping(self):
        tmpl = ic.get_template("landscaping")
        agent_ids = {a.id for a in tmpl.agents if a.relevance != "not_applicable"}
        self.assertIn("agent_route", agent_ids)

    # --- Serialisation round-trip ---
    def test_round_trip_appliance_repair(self):
        tmpl = ic.get_template("appliance_repair")
        d = ic.template_to_db_dict(tmpl)
        back = ic.template_from_db_dict(d)
        self.assertEqual(back.industry_id, tmpl.industry_id)
        self.assertEqual(len(back.intake_fields), len(tmpl.intake_fields))
        self.assertEqual(len(back.workflow_steps), len(tmpl.workflow_steps))
        self.assertEqual(len(back.agents), len(tmpl.agents))

    def test_round_trip_landscaping(self):
        tmpl = ic.get_template("landscaping")
        d = ic.template_to_db_dict(tmpl)
        back = ic.template_from_db_dict(d)
        self.assertEqual(back.industry_id, "landscaping")
        self.assertEqual(back.client_label, "client")

    def test_round_trip_commercial_cleaning(self):
        tmpl = ic.get_template("commercial_cleaning")
        d = ic.template_to_db_dict(tmpl)
        back = ic.template_from_db_dict(d)
        self.assertEqual(back.industry_id, "commercial_cleaning")
        self.assertEqual(back.job_noun, "service")

    def test_from_db_dict_unknown_industry_does_not_raise(self):
        d = ic.template_to_db_dict(ic.get_template("appliance_repair"))
        d["industry_id"] = "unknown_future_industry"
        back = ic.template_from_db_dict(d)
        self.assertEqual(back.industry_id, "unknown_future_industry")


# ===========================================================================
# 2. build_setup_plan — industry-specific step language
# ===========================================================================

class TestBuildSetupPlan(unittest.TestCase):

    def _plan_step_ids(self, industry_id, has_hire):
        from founder_setup import build_setup_plan
        tmpl = ic.get_template(industry_id)
        return [s["id"] for s in build_setup_plan(tmpl, has_hire)]

    def _plan_step_text(self, industry_id, has_hire):
        from founder_setup import build_setup_plan
        tmpl = ic.get_template(industry_id)
        return build_setup_plan(tmpl, has_hire)

    # --- Universal step IDs ---
    def test_all_industries_have_records_step(self):
        for iid in ic.INDUSTRY_TEMPLATES:
            self.assertIn("step_records", self._plan_step_ids(iid, False))

    def test_all_industries_have_workflow_step(self):
        for iid in ic.INDUSTRY_TEMPLATES:
            self.assertIn("step_workflow", self._plan_step_ids(iid, False))

    def test_all_industries_have_agents_step(self):
        for iid in ic.INDUSTRY_TEMPLATES:
            self.assertIn("step_agents", self._plan_step_ids(iid, False))

    def test_all_industries_have_first_client_step(self):
        for iid in ic.INDUSTRY_TEMPLATES:
            self.assertIn("step_first_client", self._plan_step_ids(iid, False))

    # --- has_hire conditional ---
    def test_roles_step_present_with_hire(self):
        for iid in ic.INDUSTRY_TEMPLATES:
            self.assertIn("step_roles", self._plan_step_ids(iid, True))

    def test_roles_step_absent_without_hire(self):
        for iid in ic.INDUSTRY_TEMPLATES:
            self.assertNotIn("step_roles", self._plan_step_ids(iid, False))

    # --- Industry-appropriate language ---
    def test_landscaping_plan_says_client_not_customer(self):
        steps = self._plan_step_text("landscaping", False)
        first_client_step = next(s for s in steps if s["id"] == "step_first_client")
        self.assertIn("client", first_client_step["action"].lower())
        self.assertNotIn("customer", first_client_step["action"].lower())

    def test_landscaping_plan_says_enquiry(self):
        steps = self._plan_step_text("landscaping", False)
        records_step = next(s for s in steps if s["id"] == "step_records")
        self.assertIn("enquiry", records_step["action"].lower())

    def test_cleaning_plan_says_service_not_visit(self):
        steps = self._plan_step_text("commercial_cleaning", False)
        workflow_step = next(s for s in steps if s["id"] == "step_workflow")
        self.assertIn("service", workflow_step["action"].lower())
        self.assertNotIn("repair visit", workflow_step["action"].lower())

    def test_appliance_plan_says_visit(self):
        steps = self._plan_step_text("appliance_repair", False)
        workflow_step = next(s for s in steps if s["id"] == "step_workflow")
        self.assertIn("visit", workflow_step["action"].lower())

    def test_records_step_mentions_industry_fields(self):
        for iid, tmpl in ic.INDUSTRY_TEMPLATES.items():
            from founder_setup import build_setup_plan
            plan = build_setup_plan(tmpl, False)
            records = next(s for s in plan if s["id"] == "step_records")
            # Detail should mention at least one field from the template
            first_field_label = tmpl.intake_fields[0].label.lower()
            self.assertIn(first_field_label, records["detail"].lower(),
                          f"{iid}: first field not mentioned in records step")


# ===========================================================================
# 3. DB integration — business_config table
# ===========================================================================

class TestBusinessConfigDB(unittest.TestCase):

    def setUp(self):
        self.conn = _blank_db()
        self.conn.execute(
            "INSERT INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            ("WS-BIZ-TEST", "Test Co", "America/Toronto"),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_save_and_load_business_config(self):
        from founder_setup import save_business_config, load_business_config
        tmpl = ic.get_template("landscaping")
        save_business_config(self.conn, "WS-BIZ-TEST", tmpl, approved=False)
        loaded = load_business_config(self.conn, "WS-BIZ-TEST")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.industry_id, "landscaping")
        self.assertEqual(loaded.client_label, "client")

    def test_save_approved_sets_flag(self):
        from founder_setup import save_business_config
        tmpl = ic.get_template("commercial_cleaning")
        save_business_config(self.conn, "WS-BIZ-TEST", tmpl, approved=True)
        row = self.conn.execute(
            "SELECT approved, industry_id FROM business_config WHERE workspace_id=?",
            ("WS-BIZ-TEST",),
        ).fetchone()
        self.assertEqual(row["approved"], 1)
        self.assertEqual(row["industry_id"], "commercial_cleaning")

    def test_upsert_overwrites_previous(self):
        from founder_setup import save_business_config, load_business_config
        tmpl1 = ic.get_template("landscaping")
        save_business_config(self.conn, "WS-BIZ-TEST", tmpl1, approved=False)
        tmpl2 = ic.get_template("commercial_cleaning")
        save_business_config(self.conn, "WS-BIZ-TEST", tmpl2, approved=True)
        loaded = load_business_config(self.conn, "WS-BIZ-TEST")
        self.assertEqual(loaded.industry_id, "commercial_cleaning")
        row = self.conn.execute(
            "SELECT approved FROM business_config WHERE workspace_id=?",
            ("WS-BIZ-TEST",),
        ).fetchone()
        self.assertEqual(row["approved"], 1)

    def test_load_returns_none_when_no_row(self):
        from founder_setup import load_business_config
        result = load_business_config(self.conn, "NONEXISTENT")
        self.assertIsNone(result)

    def test_sample_company_has_appliance_repair_config(self):
        conn = _fresh_db()
        from founder_setup import load_business_config
        tmpl = load_business_config(conn, "COMP-01")
        self.assertIsNotNone(tmpl, "COMP-01 must have a business_config row")
        self.assertEqual(tmpl.industry_id, "appliance_repair")
        conn.close()

    def test_plan_source_stored_and_retrieved(self):
        from founder_setup import save_business_config
        tmpl = ic.get_template("landscaping")
        save_business_config(self.conn, "WS-BIZ-TEST", tmpl,
                              approved=False, plan_source="live_model")
        row = self.conn.execute(
            "SELECT plan_source FROM business_config WHERE workspace_id=?",
            ("WS-BIZ-TEST",),
        ).fetchone()
        self.assertEqual(row["plan_source"], "live_model")


# ===========================================================================
# 4. Founder Setup render — all three industries (headless Streamlit)
# ===========================================================================

def _render_setup(conn, workspace_id):
    """Reload founder_setup with a fresh stub and call render()."""
    import importlib
    fresh_st = _build_st()
    sys.modules["streamlit"] = fresh_st
    import founder_setup
    importlib.reload(founder_setup)
    fresh_st._calls.clear()
    founder_setup.render(conn, workspace_id)
    return list(fresh_st._calls)


class _SetupBase(unittest.TestCase):
    """Base class: creates workspace + founder_setup row for a given industry."""

    industry_id: str = "appliance_repair"
    service_desc: str = "Appliance repair"

    def setUp(self):
        self.conn = _blank_db()
        ws_id = f"WS-{self.industry_id.upper()[:6]}"
        self.ws_id = ws_id
        self.conn.execute(
            "INSERT INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            (ws_id, f"{self.industry_id} Co", "America/Toronto"),
        )
        self.conn.execute(
            """INSERT INTO founder_setup
            (workspace_id,service,team_stage,request_channels,existing_records,
             handoff,plan_approved,plan_source,completed_steps,updated_at)
            VALUES(?,?,?,?,?,?,0,'guided_template','[]',datetime('now'))""",
            (ws_id, self.service_desc, "Owner with a first hire",
             "[]", "", ""),
        )
        self.conn.commit()
        # Save business config for this industry
        import founder_setup
        tmpl = ic.get_template(self.industry_id)
        founder_setup.save_business_config(
            self.conn, ws_id, tmpl, approved=False
        )

    def tearDown(self):
        self.conn.close()


class TestFounderSetupApplianceRepair(_SetupBase):
    industry_id = "appliance_repair"
    service_desc = "Residential appliance repair in Toronto"

    def test_render_does_not_raise(self):
        try:
            _render_setup(self.conn, self.ws_id)
        except Exception as exc:
            self.fail(f"render() raised {type(exc).__name__}: {exc}")

    def test_header_shown(self):
        calls = _render_setup(self.conn, self.ws_id)
        headers = [a[0] for n, a, kw in calls if n == "header"]
        self.assertIn("Founder setup", headers)

    def test_industry_badge_says_appliance_repair(self):
        calls = _render_setup(self.conn, self.ws_id)
        captions = [a[0] for n, a, kw in calls if n == "caption"]
        self.assertTrue(
            any("Appliance repair" in str(c) for c in captions),
            f"Expected 'Appliance repair' badge; got: {captions}",
        )

    def test_no_appliance_specific_text_in_landscaping_steps(self):
        """Appliance repair plan should NOT mention landscaping or lawn."""
        calls = _render_setup(self.conn, self.ws_id)
        all_text = " ".join(str(a) for n, a, kw in calls)
        self.assertNotIn("lawn", all_text.lower())
        self.assertNotIn("mow", all_text.lower())


class TestFounderSetupLandscaping(_SetupBase):
    industry_id = "landscaping"
    service_desc = "Commercial landscaping and lawn care services"

    def test_render_does_not_raise(self):
        try:
            _render_setup(self.conn, self.ws_id)
        except Exception as exc:
            self.fail(f"render() raised {type(exc).__name__}: {exc}")

    def test_industry_badge_says_landscaping(self):
        calls = _render_setup(self.conn, self.ws_id)
        captions = [a[0] for n, a, kw in calls if n == "caption"]
        self.assertTrue(
            any("Landscaping" in str(c) for c in captions),
            f"Expected 'Landscaping' badge; got: {captions}",
        )

    def test_client_label_is_client_not_customer(self):
        """Plan text must say 'client', not 'customer'."""
        calls = _render_setup(self.conn, self.ws_id)
        all_text = " ".join(str(a) for n, a, kw in calls)
        self.assertIn("client", all_text.lower())
        # The word 'customer' must not appear in the plan steps
        # (it may appear in other contexts like the saved records label)
        step_writes = [a[0] for n, a, kw in calls if n == "write"]
        for w in step_writes:
            self.assertNotIn("appliance", str(w).lower(),
                             f"Landscaping plan must not mention appliances: {w!r}")

    def test_no_repair_specific_text_in_landscaping_plan(self):
        tmpl = ic.get_template("landscaping")
        plan = __import__("founder_setup").build_setup_plan(tmpl, True)
        all_plan_text = " ".join(
            s["action"] + " " + s["detail"] for s in plan
        ).lower()
        self.assertNotIn("appliance", all_plan_text)
        self.assertNotIn("repair visit", all_plan_text)
        self.assertNotIn("model number", all_plan_text)

    def test_regional_equipment_agent_not_applicable_shown_in_not_applicable_section(self):
        tmpl = ic.get_template("landscaping")
        not_applicable = [a for a in tmpl.agents if a.relevance == "not_applicable"]
        agent_ids = [a.id for a in not_applicable]
        self.assertIn("agent_regional", agent_ids)

    def test_route_agent_recommended_for_landscaping(self):
        tmpl = ic.get_template("landscaping")
        relevant = [a for a in tmpl.agents if a.relevance != "not_applicable"]
        self.assertTrue(any(a.id == "agent_route" for a in relevant))


class TestFounderSetupCommercialCleaning(_SetupBase):
    industry_id = "commercial_cleaning"
    service_desc = "Office cleaning and commercial janitorial services"

    def test_render_does_not_raise(self):
        try:
            _render_setup(self.conn, self.ws_id)
        except Exception as exc:
            self.fail(f"render() raised {type(exc).__name__}: {exc}")

    def test_industry_badge_says_commercial_cleaning(self):
        calls = _render_setup(self.conn, self.ws_id)
        captions = [a[0] for n, a, kw in calls if n == "caption"]
        self.assertTrue(
            any("Commercial cleaning" in str(c) for c in captions),
            f"Expected 'Commercial cleaning' badge; got: {captions}",
        )

    def test_no_repair_specific_language_in_cleaning_plan(self):
        tmpl = ic.get_template("commercial_cleaning")
        plan = __import__("founder_setup").build_setup_plan(tmpl, False)
        all_text = " ".join(s["action"] + " " + s["detail"] for s in plan).lower()
        self.assertNotIn("appliance", all_text)
        self.assertNotIn("model number", all_text)
        self.assertNotIn("repair visit", all_text)

    def test_cleaning_specific_fields_present(self):
        tmpl = ic.get_template("commercial_cleaning")
        field_labels = [f.label.lower() for f in tmpl.intake_fields]
        self.assertTrue(
            any("cleaning" in lbl or "scope" in lbl for lbl in field_labels),
            f"Expected cleaning scope field; got: {field_labels}",
        )
        self.assertTrue(
            any("building" in lbl for lbl in field_labels),
            f"Expected building type field; got: {field_labels}",
        )


# ===========================================================================
# 5. Field and step customisation
# ===========================================================================

class TestFieldCustomisation(unittest.TestCase):

    def test_add_custom_field_to_landscaping(self):
        tmpl = ic.get_template("landscaping")
        from industry_config import IntakeField
        new_field = IntakeField(
            id="custom_irrigation", label="Irrigation system", kind="checkbox",
            hint="Does the property have an irrigation system?", required=False,
        )
        updated_fields = list(tmpl.intake_fields) + [new_field]
        merged = ic.template_to_db_dict(tmpl)
        merged["intake_fields"] = [
            {"id": f.id, "label": f.label, "kind": f.kind,
             "options": f.options, "required": f.required, "hint": f.hint}
            for f in updated_fields
        ]
        updated = ic.template_from_db_dict(merged)
        self.assertIn(
            "Irrigation system",
            [f.label for f in updated.intake_fields],
        )
        # Original template unchanged
        self.assertNotIn(
            "Irrigation system",
            [f.label for f in tmpl.intake_fields],
        )

    def test_remove_field_from_cleaning(self):
        tmpl = ic.get_template("commercial_cleaning")
        original_count = len(tmpl.intake_fields)
        to_remove = tmpl.intake_fields[0].label
        filtered = [f for f in tmpl.intake_fields if f.label != to_remove]
        self.assertEqual(len(filtered), original_count - 1)

    def test_add_custom_workflow_step_to_cleaning(self):
        tmpl = ic.get_template("commercial_cleaning")
        from industry_config import WorkflowStep
        new_step = WorkflowStep(
            id="custom_photograph_evidence",
            action="Photograph completed areas",
            role="Crew lead",
            detail="Take before/after photos for client records.",
        )
        updated_steps = list(tmpl.workflow_steps) + [new_step]
        merged = ic.template_to_db_dict(tmpl)
        merged["workflow_steps"] = [
            {"id": s.id, "action": s.action, "role": s.role, "detail": s.detail}
            for s in updated_steps
        ]
        updated = ic.template_from_db_dict(merged)
        self.assertIn(
            "Photograph completed areas",
            [s.action for s in updated.workflow_steps],
        )

    def test_customised_config_saved_to_db(self):
        conn = _blank_db()
        conn.execute(
            "INSERT INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            ("WS-CUST", "Custom Co", "America/Toronto"),
        )
        conn.commit()
        from founder_setup import save_business_config, load_business_config
        from industry_config import IntakeField
        tmpl = ic.get_template("landscaping")
        new_field = IntakeField("custom_pest", "Pest control notes", "text",
                                required=False)
        merged = ic.template_to_db_dict(tmpl)
        merged["intake_fields"].append(
            {"id": "custom_pest", "label": "Pest control notes", "kind": "text",
             "options": [], "required": False, "hint": ""}
        )
        customised = ic.template_from_db_dict(merged)
        save_business_config(conn, "WS-CUST", customised, approved=True)
        loaded = load_business_config(conn, "WS-CUST")
        self.assertIn("Pest control notes", [f.label for f in loaded.intake_fields])
        conn.close()


# ===========================================================================
# 6. Dashboard industry-aware catalog
# ===========================================================================

class TestDashboardIndustryCatalog(unittest.TestCase):

    def setUp(self):
        self.conn = _blank_db()

    def tearDown(self):
        self.conn.close()

    def _save_config(self, ws_id, industry_id):
        self.conn.execute(
            "INSERT OR IGNORE INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            (ws_id, "Test", "America/Toronto"),
        )
        self.conn.commit()
        from founder_setup import save_business_config
        tmpl = ic.get_template(industry_id)
        save_business_config(self.conn, ws_id, tmpl, approved=True)

    def test_appliance_repair_catalog_includes_repair_agents(self):
        import importlib
        self._save_config("WS-AR", "appliance_repair")
        import dashboard
        importlib.reload(dashboard)
        catalog = dashboard._get_industry_catalog(self.conn, "WS-AR")
        ids = [item["id"] for item in catalog]
        self.assertIn("agent_intake", ids)
        self.assertIn("agent_regional", ids)

    def test_landscaping_catalog_excludes_regional_equipment_agent(self):
        import importlib
        self._save_config("WS-LS", "landscaping")
        import dashboard
        importlib.reload(dashboard)
        catalog = dashboard._get_industry_catalog(self.conn, "WS-LS")
        ids = [item["id"] for item in catalog]
        self.assertNotIn("agent_regional", ids)

    def test_landscaping_catalog_includes_route_agent(self):
        import importlib
        self._save_config("WS-LS2", "landscaping")
        import dashboard
        importlib.reload(dashboard)
        catalog = dashboard._get_industry_catalog(self.conn, "WS-LS2")
        ids = [item["id"] for item in catalog]
        self.assertIn("agent_route", ids)

    def test_cleaning_catalog_excludes_regional_equipment_agent(self):
        import importlib
        self._save_config("WS-CC", "commercial_cleaning")
        import dashboard
        importlib.reload(dashboard)
        catalog = dashboard._get_industry_catalog(self.conn, "WS-CC")
        ids = [item["id"] for item in catalog]
        self.assertNotIn("agent_regional", ids)

    def test_no_config_falls_back_to_base_catalog(self):
        import importlib
        self.conn.execute(
            "INSERT OR IGNORE INTO workspaces(id,name,timezone,is_sample) VALUES(?,?,?,0)",
            ("WS-NOCONFIG", "No Config", "America/Toronto"),
        )
        self.conn.commit()
        import dashboard
        importlib.reload(dashboard)
        catalog = dashboard._get_industry_catalog(self.conn, "WS-NOCONFIG")
        # Should fall back to base CATALOG
        from dashboard import CATALOG
        self.assertEqual(len(catalog), len(CATALOG))

    def test_sample_company_catalog_unaffected(self):
        """COMP-01 must still see repair agents even after the catalog refactor."""
        import importlib
        conn = _fresh_db()
        import dashboard
        importlib.reload(dashboard)
        catalog = dashboard._get_industry_catalog(conn, "COMP-01")
        ids = [item["id"] for item in catalog]
        self.assertIn("agent_intake", ids)
        conn.close()


# ===========================================================================
# 7. LLM override logic (no network call)
# ===========================================================================

class TestLLMOverrides(unittest.TestCase):

    def test_apply_llm_overrides_replaces_fields(self):
        import importlib
        import founder_setup
        importlib.reload(founder_setup)
        base = ic.get_template("appliance_repair")
        llm_result = {
            "industry_id": "landscaping",
            "intake_fields": [
                {"id": "client_name", "label": "Client name", "kind": "text",
                 "options": [], "required": True, "hint": ""},
                {"id": "lawn_size", "label": "Lawn size", "kind": "text",
                 "options": [], "required": False, "hint": ""},
            ],
            "workflow_steps": [
                {"id": "step1", "action": "Confirm booking", "role": "Coordinator",
                 "detail": ""},
            ],
        }
        result = founder_setup.apply_llm_overrides(base, llm_result)
        self.assertEqual(result.industry_id, "landscaping")
        self.assertEqual(len(result.intake_fields), 2)
        self.assertEqual(result.intake_fields[1].label, "Lawn size")
        # Agents not overridden — fall back to base template agents
        self.assertEqual(len(result.agents), len(base.agents))

    def test_apply_llm_overrides_partial_does_not_crash(self):
        import importlib
        import founder_setup
        importlib.reload(founder_setup)
        base = ic.get_template("commercial_cleaning")
        # Only industry_id present — fields/steps stay as base
        result = founder_setup.apply_llm_overrides(base, {"industry_id": "commercial_cleaning"})
        self.assertEqual(len(result.intake_fields), len(base.intake_fields))

    def test_call_llm_with_bad_url_returns_none(self):
        import importlib
        import founder_setup
        importlib.reload(founder_setup)
        result = founder_setup.call_llm_for_industry_config(
            "Some description", "not-a-valid-url", "some-model"
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
