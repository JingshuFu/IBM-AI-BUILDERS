"""Exercise the independent desk against isolated SQLite files."""
import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from db import get_conn, init_db, seed_sample_company
from desk_jobs import init_schema, overview_ticket, show, submit


class DeskJobTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.filename = Path(directory.name) / "test.db"
        self.db = get_conn(self.filename)
        self.addCleanup(self.db.close)
        init_db(self.db)
        seed_sample_company(self.db)
        init_schema(self.db)
        self.db.execute("INSERT INTO workspaces(id,name) VALUES('EMPTY','New service company')")
        self.db.commit()
        patcher = patch.dict(os.environ, {"INTAKE_MODEL_URL": "", "INTAKE_MODEL_NAME": ""})
        patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, page, *, ws="COMP-01", conn=None, **fields):
        connection = conn or self.db
        with connection:
            return submit(connection, ws, page, {k: [v] for k, v in fields.items()})

    def test_review_dispatch_followup_and_report(self):
        self.assertEqual("MSG-101", overview_ticket(self.db, "COMP-01")["ref"])
        self.post("workflows", action="photo_rule", version="VISIT-v1", technician="TECH-02")
        self.post("intake", action="prepare", source="MSG-101")
        self.assertEqual("In review", overview_ticket(self.db, "COMP-01")["status"])
        self.post("intake", action="sample_reply", source="MSG-101", revision="1")
        _, html = show(self.db, "COMP-01", "intake", {"draft": ["MSG-101"]})
        self.assertIn("15:00", html)
        self.assertIn("KB-01", html)
        ap = self.db.execute("SELECT id FROM appliances WHERE site_id='S-04' AND lower(location)='upstairs'").fetchone()["id"]
        fields = dict(action="confirm", source="MSG-101", revision="2", appliance=ap, symptom="Washer will not drain",
                      date="2026-12-10", access="15:00")

        def confirm(_):
            conn = get_conn(self.filename)
            try:
                return self.post("intake", conn=conn, **fields)
            finally:
                conn.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(confirm, range(2)))
        self.assertEqual(results[0], results[1])
        order = parse_qs(urlsplit(results[0]).query)["order"][0]
        self.assertEqual(1, self.db.execute("SELECT count(*) FROM work_orders WHERE source_message_id='MSG-101'").fetchone()[0])
        self.assertEqual(order, overview_ticket(self.db, "COMP-01")["ref"])
        task = self.db.execute("SELECT * FROM follow_ups WHERE work_order_id=?", (order,)).fetchone()
        self.assertEqual(task["owner_technician_id"], "TECH-02")
        with self.assertRaises(ValueError):
            self.post("calendar", action="schedule", order=order, technician="TECH-02", date="2026-12-10", start="14:40", end="15:40")
        self.post("calendar", action="schedule", order=order, technician="TECH-02", date="2026-12-10", start="15:30", end="16:30")
        report = dict(action="report", order=order, findings="Cleaned washer filter", outcome="Drain tested", minutes="48", materials="")
        self.post("calendar", **report)
        self.post("calendar", **report)
        self.assertEqual(1, self.db.execute("SELECT count(*) FROM source_notes WHERE work_order_id=?", (order,)).fetchone()[0])
        completed = self.db.execute("SELECT completed_at FROM work_orders WHERE id=?", (order,)).fetchone()[0]
        timestamp = datetime.fromisoformat(completed)
        self.assertEqual("2026-12-10", timestamp.date().isoformat())
        self.assertEqual(timedelta(hours=-5), timestamp.utcoffset())
        _, html = show(self.db, "COMP-01", "calendar", {"order": [order]})
        self.assertIn("Cleaned washer filter", html)
        self.post("follow-ups", action="complete_task", task=task["id"])
        self.assertEqual("done", self.db.execute("SELECT status FROM follow_ups WHERE id=?", (task["id"],)).fetchone()[0])

    def test_source_and_record_isolation(self):
        self.assertNotIn("MSG-101", show(self.db, "EMPTY", "intake", {})[1])
        for page, args in (("intake", {"source": ["MSG-101"]}), ("calendar", {"order": ["WO-001"]})):
            with self.assertRaises(ValueError):
                show(self.db, "EMPTY", page, args)
        with self.assertRaises(ValueError):
            self.post("intake", ws="EMPTY", action="prepare", site="S-04", channel="Email", note="Washer issue")
        url = self.post("intake", action="prepare", site="S-04", channel="Email", note="<script>washer issue</script>")
        source = parse_qs(urlsplit(url).query)["draft"][0]
        self.assertIn("&lt;script&gt;", show(self.db, "COMP-01", "intake", {"draft": [source]})[1])
        with self.assertRaises(ValueError):
            self.post("intake", action="confirm", source=source, revision="1", appliance="other-company", symptom="x",
                      date="2026-12-10", access="15:00")
        with self.assertRaises(ValueError):
            self.post("intake", action="clarify", source=source, revision="0", reply="upstairs")

    def test_reviewed_date_and_latest_workflow(self):
        self.post("workflows", action="photo_rule", version="VISIT-v1", technician="TECH-01")
        self.post("workflows", action="photo_rule", version="VISIT-v2", technician="TECH-02")
        self.post("intake", action="prepare", source="MSG-101")
        ap = self.db.execute("SELECT id FROM appliances WHERE site_id='S-04' LIMIT 1").fetchone()[0]
        url = self.post("intake", action="confirm", source="MSG-101", revision="1", appliance=ap, symptom="Washer",
                        date="2026-12-14", access="09:00")
        order = parse_qs(urlsplit(url).query)["order"][0]
        result = self.db.execute("SELECT service_date, workflow_id FROM work_orders WHERE id=?", (order,)).fetchone()
        self.assertEqual(("2026-12-14", "VISIT-v3"), tuple(result))

    def test_new_company_shift_is_repeatable(self):
        fields = dict(action="add_shift", technician="", name="Robin", date="2026-12-12", start="08:00", end="16:00")
        for _ in range(2):
            self.post("calendar", ws="EMPTY", **fields)
        self.assertEqual(1, self.db.execute("SELECT count(*) FROM shifts WHERE workspace_id='EMPTY'").fetchone()[0])
        self.assertEqual(1, self.db.execute("SELECT count(*) FROM technicians WHERE workspace_id='EMPTY'").fetchone()[0])
        with self.assertRaises(ValueError):
            self.post("calendar", ws="EMPTY", **{**fields, "start": "12:00", "end": "18:00"})


if __name__ == "__main__":
    unittest.main()
