"""Regressions for dashboard totals, drilldowns and saved layouts."""
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import db
import desk_dashboard
import desk_jobs


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.get_or_init(":memory:")
        self.addCleanup(self.conn.close)
        desk_jobs.init_schema(self.conn)

    def snapshot(self):
        _, html = desk_dashboard.overview(self.conn, "COMP-01")
        payload = re.search(r'<script id="desk-data" type="application/json">(.*?)</script>', html)
        return json.loads(payload[1])["snapshot"]

    def test_service_status_and_links_use_the_same_local_day(self):
        self.conn.execute("UPDATE work_orders SET service_date='2026-12-09' WHERE id='WO-003'")
        self.conn.execute("UPDATE work_orders SET completed_at='2026-12-11 03:30:00' WHERE id='WO-001'")
        data = self.snapshot()
        self.assertEqual(data["counts"], {"visits": 2, "unassigned": 1, "completed": 1})
        self.assertEqual(data["statusCounts"], {"scheduled": 1, "unassigned": 0, "completed": 1})
        self.assertIn("WO-001", desk_dashboard.orders(self.conn, "COMP-01", {"filter": ["completed"]})[1])
        self.assertNotIn("WO-003", desk_dashboard.orders(self.conn, "COMP-01", {"filter": ["today-unassigned"]})[1])
        self.conn.execute("UPDATE work_orders SET completed_at='2026-12-11 05:00:00' WHERE id='WO-001'")
        self.assertEqual(self.snapshot()["counts"]["completed"], 0)

    def test_pins_survive_reopening_and_seed(self):
        self.assertIn("results", self.snapshot()["layout"])
        pins = ["daily_figures", "team_follow_ups", "metric_today_visits"]
        desk_dashboard.submit(self.conn, "COMP-01", "customize", {"pin": pins})
        self.assertEqual(desk_dashboard.layout(self.conn, "COMP-01"), pins)
        desk_dashboard.submit(self.conn, "COMP-01", "customize", {})
        db.seed_sample_company(self.conn)
        self.assertEqual(self.snapshot()["layout"], [])
