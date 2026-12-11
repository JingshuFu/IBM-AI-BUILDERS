"""Workspace-level regressions for HTTP founder, customer and evidence forms."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import db
import desk_founder as desk
from founder_domain import load_business_config


def fields(**values):
    return {key: value if isinstance(value, list) else [value] for key, value in values.items()}


class FounderDeskTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.get_conn(":memory:")
        db.init_db(self.conn)
        db.seed_sample_company(self.conn)
        self.conn.execute("INSERT INTO workspaces(id,name) VALUES('blank','New company')")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def profile(self, channels, service="Office cleaning"):
        return desk.submit(self.conn, "blank", "founder", fields(
            action="profile", name="Crew", service=service, team="Solo founder", channels=channels))

    def approve(self):
        t = load_business_config(self.conn, "blank")
        return desk.submit(self.conn, "blank", "founder", fields(
            action="approve", field=[f.id for f in t.intake_fields],
            step_action=[s.action for s in t.workflow_steps], step_role=[s.role for s in t.workflow_steps]))

    def test_multichannel_legacy_and_empty(self):
        self.profile(["Phone", "SMS", "Email"])
        ref = "SELECT request_channels FROM founder_setup WHERE workspace_id='blank'"
        self.assertEqual(json.loads(self.conn.execute(ref).fetchone()[0]), ["Phone", "SMS", "Email"])
        self.conn.execute("UPDATE founder_setup SET request_channels='email' WHERE workspace_id='blank'")
        self.assertIn('value="Email" checked', desk.show(self.conn, "blank", "founder", {})[1])
        self.profile([])
        self.assertEqual(json.loads(self.conn.execute(ref).fetchone()[0]), [])

    def test_first_approval_seeds_dashboard_and_preserves_explicit_empty_layout(self):
        self.profile(["Phone"])
        self.approve()
        row = self.conn.execute("SELECT item_ids FROM dashboard_layout WHERE workspace_id='blank'")
        pins = json.loads(row.fetchone()[0])
        self.assertIn("daily_figures", pins)
        self.assertIn("agent_intake", pins)
        self.assertNotIn("agent_regional", pins)
        self.assertIn("Open owner dashboard", desk.show(self.conn, "blank", "founder", {})[1])
        self.conn.execute("UPDATE dashboard_layout SET item_ids='[]' WHERE workspace_id='blank'")
        self.approve()
        self.assertEqual(self.conn.execute("SELECT item_ids FROM dashboard_layout WHERE workspace_id='blank'").fetchone()[0], "[]")
        self.assertEqual(self.conn.execute("SELECT count(*) FROM workflows WHERE workspace_id='blank'").fetchone()[0], 1)

    def test_versioned_approval_and_industry_specific_capture(self):
        self.profile(["Email"])
        self.approve()
        t = load_business_config(self.conn, "blank")
        form = fields(action="approve", field=[f.id for f in t.intake_fields], new_field="Door code policy",
                      step_action=[s.action for s in t.workflow_steps], step_role=[s.role for s in t.workflow_steps],
                      new_action="Check supply closet", new_role="Crew lead")
        desk.submit(self.conn, "blank", "founder", form)
        versions = self.conn.execute("SELECT id,steps FROM workflows WHERE workspace_id='blank' ORDER BY id").fetchall()
        self.assertEqual([r["id"] for r in versions], ["VISIT-v1", "VISIT-v2"])
        self.assertEqual(json.loads(versions[1]["steps"])[-1]["action"], "Check supply closet")
        t = load_business_config(self.conn, "blank")
        record = fields(action="site", name="Acme", address="42 King", region="East", detail_area_sqft="2400")
        record["detail_" + t.intake_fields[-1].id] = ["Call first"]
        desk.submit(self.conn, "blank", "customers", record)
        directory = desk.show(self.conn, "blank", "customers", {})[1]
        self.assertIn("Door code policy · Call first", directory)
        self.assertIn("2400", directory)
        self.assertNotIn("Call first", desk.show(self.conn, "COMP-01", "customers", {})[1])

    def test_equipment_evidence_quality_scope_and_write_rollback(self):
        self.profile(["Phone"], service="Appliance repair")
        target = fields(action="site", name="House", address="123 Test St", region="East", type="Washer",
                        model="LOCAL-X", location="Basement", evidence="label")
        desk.submit(self.conn, "blank", "customers", target)
        site = self.conn.execute("SELECT id FROM sites WHERE workspace_id='blank'").fetchone()[0]
        other = fields(action="asset", site_id=site, type="Washer", location="Kitchen",
                       model="UNVERIFIED-Z", evidence="reported")
        desk.submit(self.conn, "blank", "customers", other)
        _, record = desk.show(self.conn, "blank", "equipment", fields(collection="archive", target=site))
        self.assertIn("2 physical units · 1 verified · 1 unresolved", record)
        self.assertIn("Ambiguous unit", record)
        self.assertNotIn("DEMO-", record)
        self.assertIn("LOCAL-X", record)
        self.assertNotIn("LOCAL-X", desk.show(self.conn, "COMP-01", "equipment", {})[1])
        private = desk.submit(self.conn, "COMP-01", "customers", other)
        self.assertIsInstance(private, tuple)
        self.assertNotIn("House · 123 Test St", private[1])
        bad = fields(action="site", name="Never written", address="19 Park", model="missing type")
        desk.submit(self.conn, "blank", "customers", bad)
        self.assertFalse(self.conn.execute("SELECT * FROM customers WHERE name='Never written'").fetchone())

    def test_model_fallback_notice_and_saved_template(self):
        f = fields(action="profile", name="Retail", service="Appliance repair", model="yes")
        with patch.dict("os.environ", {"SETUP_MODEL_URL": "http://localhost/model", "SETUP_MODEL_NAME": "test"}), \
                patch.object(desk, "call_llm_for_industry_config", return_value=None):
            self.assertIn("model-fallback", desk.submit(self.conn, "blank", "founder", f))
        self.assertEqual(self.conn.execute("SELECT plan_source FROM founder_setup WHERE workspace_id='blank'").fetchone()[0],
                         "guided_template")
