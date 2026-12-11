"""Integration checks for workspace-scoped operations and source imports."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import db
import desk_operations as ops


class DeskOperationsTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.get_conn(":memory:")
        self.addCleanup(self.conn.close)
        db.init_db(self.conn)
        db.seed_sample_company(self.conn)
        self.sample = self.conn.execute("SELECT id FROM workspaces WHERE is_sample=1").fetchone()[0]
        self.blank = "EMPTY"
        self.conn.execute("INSERT INTO workspaces(id,name) VALUES(?,?)", (self.blank, "New repair shop"))

    def post(self, ws, page, **values):
        return ops.submit(self.conn, ws, page, {k: [v] for k, v in values.items()})

    def test_daily_receipts_and_odometer_readings(self):
        self.assertIn("CAD 240.00", ops.show(self.conn, self.sample, "daily", {})[1])
        self.assertIn("18 km", ops.show(self.conn, self.sample, "daily", {})[1])
        self.assertIn("CAD 95.00", ops.show(self.conn, self.sample, "daily", {"date": ["2026-12-03"]})[1])
        self.assertIn("CAD 0.00", ops.show(self.conn, self.blank, "daily", {})[1])

    def test_restock_retries_and_local_connection(self):
        fields = dict(action="restock", product="SKU-CLAMP", offer="OFFER-01", quantity="4")
        self.post(self.sample, "stock", **fields)
        self.post(self.sample, "stock", **fields)
        with self.assertRaises(ValueError):
            self.post(self.blank, "stock", **fields)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM restock_drafts").fetchone()[0], 1)
        stock = ops.show(self.conn, self.sample, "stock", {"product": ["SKU-CLAMP"]})[1]
        self.assertIn("2 on hand", stock)
        self.assertIn("CAD 13.00 before tax", stock)
        self.post(self.sample, "agents", action="connection", agent="AGENT-OFFERS", connected="1")
        self.assertIn("North Parts Demo", ops.show(self.conn, self.sample, "agents", {})[1])
        with self.assertRaises(ValueError):
            self.post(self.blank, "agents", action="connection", agent="AGENT-OFFERS", connected="0")

    def test_review_import_existing_sites_and_replay(self):
        content = 'Account,Street,Device,Model\n"A&B, Ltd",1 North Rd,Washer,W-1\n'
        mapped = dict(csv=content, customer="Account", address="Street", appliance="Device", model="Model")
        preview = self.post(self.blank, "import", action="review", csv=content)
        self.assertIn("A&amp;B, Ltd", preview[1])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM import_sources").fetchone()[0], 0)
        first = self.post(self.blank, "import", action="confirm", **mapped)
        self.assertEqual(first, self.post(self.blank, "import", action="confirm", **mapped))
        second = dict(mapped, csv=content + '"A&B, Ltd",1 North Rd,Dryer,D-2\n')
        self.post(self.blank, "import", action="confirm", **second)
        for table, expected in [("customers", 1), ("sites", 1), ("appliances", 2), ("import_sources", 2), ("source_notes", 2)]:
            self.assertEqual(self.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE workspace_id=?", (self.blank,)).fetchone()[0], expected)
        note = self.conn.execute("SELECT n.text FROM appliances a JOIN source_notes n ON n.id=a.model_source_id "
                                 "WHERE a.workspace_id=? AND a.model='W-1'", (self.blank,)).fetchone()[0]
        self.assertIn("record 1", note)
        sid = self.conn.execute("SELECT id FROM import_sources LIMIT 1").fetchone()[0]
        with self.assertRaises(ValueError):
            ops.show(self.conn, self.sample, "import", {"source": [sid]})

    def test_malformed_csv_and_invalid_approver(self):
        with self.assertRaises(ValueError):
            self.post(self.blank, "import", action="confirm", csv="A,B\ngood,1 King\nbad,", customer="A", address="B")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM customers WHERE workspace_id=?", (self.blank,)).fetchone()[0], 0)
        self.post(self.blank, "import", action="note", text="Check the label.")
        self.post(self.blank, "import", action="note", text="Check the label.")
        note = self.conn.execute("SELECT id FROM source_notes WHERE workspace_id=?", (self.blank,)).fetchone()[0]
        self.post(self.blank, "knowledge", action="propose", note=note, text="Photograph the label.")
        reminder = self.conn.execute("SELECT id FROM knowledge_entries WHERE workspace_id=?", (self.blank,)).fetchone()[0]
        approval = dict(action="approve", entry=reminder, text="Save the label photo.")
        with self.assertRaises(ValueError):
            self.post(self.blank, "knowledge", approver="TECH-01", **approval)
        self.conn.execute("INSERT INTO technicians(id,workspace_id,name,role) VALUES('LOCAL',?,'Alex','Owner')", (self.blank,))
        self.post(self.blank, "knowledge", approver="LOCAL", **approval)
        html = ops.show(self.conn, self.blank, "knowledge", {})[1]
        self.assertIn("Approved · Alex", html)
        self.assertIn("Check the label.", html)


if __name__ == "__main__":
    unittest.main()
