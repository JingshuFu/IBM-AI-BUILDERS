"""Independent synthetic holdouts for regional equipment evidence lookup."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import regional_equipment_agent as agent


HERE = Path(__file__).resolve().parent
AGENT = HERE / "regional_equipment_agent.py"


def holdout_records():
    def observation(unit, model, kind, reference, day):
        return {
            "id": f"OBS-{reference}",
            "unit_id": unit,
            "model": model,
            "kind": kind,
            "source_id": reference,
            "observed_on": f"2026-11-{day:02d}",
            "excerpt": f"Synthetic {kind} for {unit} reporting {model}.",
        }

    return {
        "company_id": "HOLDOUT-SERVICE",
        "synthetic": True,
        "as_of": "2026-12-01",
        "areas": [
            {"id": "PINE", "name": "Pine Quay"},
            {"id": "ELM", "name": "Elm Meadows"},
        ],
        "sites": [
            {"id": "P1", "area_id": "PINE", "name": "Quay Cottage", "address": "1 Fictional Reach"},
            {"id": "P2", "area_id": "PINE", "name": "Quay Annex", "address": "2 Fictional Reach"},
            {"id": "E1", "area_id": "ELM", "name": "Meadow House", "address": "1 Fictional Rise"},
        ],
        "units": [
            {"id": "P1-L", "site_id": "P1", "type": "Dryer", "location": "Lower"},
            {"id": "P1-U", "site_id": "P1", "type": "Dryer", "location": "Upper"},
            {"id": "P2-D", "site_id": "P2", "type": "Dryer", "location": "Utility"},
            {"id": "E1-D", "site_id": "E1", "type": "Dryer", "location": "Main"},
        ],
        "observations": [
            observation("P1-L", "PX-10", "model_label", "LABEL-L", 1),
            observation("P1-L", "PX-10", "service_record", "RETURN-L", 8),
            observation("P1-U", "PX-10", "occupant_report", "CALL-U", 9),
            observation("P2-D", "PX-20", "model_label", "LABEL-D1", 10),
            observation("P2-D", "PX-21", "model_label", "LABEL-D2", 12),
            observation("E1-D", "ELM-ONLY", "model_label", "ELM-LABEL", 14),
        ],
    }


class RegionalEquipmentHoldout(unittest.TestCase):
    def setUp(self):
        self.records = holdout_records()

    def query(self, site=None, unit=None, **overrides):
        arguments = {
            "company": "HOLDOUT-SERVICE",
            "area": "PINE",
            "equipment_type": "Dryer",
            "site": site,
            "unit": unit,
        }
        return agent.lookup(self.records, **(arguments | overrides))

    def test_area_counts_distinct_physical_units(self):
        result = self.query(area="pine quay", equipment_type="DRYER")
        self.assertEqual((result["unit_count"], result["site_count"]), (3, 2))
        self.assertEqual((result["verified_count"], result["unknown_count"]), (1, 2))
        self.assertEqual(result["models"], [{"model": "PX-10", "unit_count": 1, "unit_ids": ["P1-L"]}])
        self.assertNotIn("ELM-ONLY", json.dumps(result))

    def test_verified_target_has_its_original_dated_sources(self):
        target = self.query("1 Fictional Reach", "P1-L")["target"]
        self.assertEqual((target["status"], target["model"]), ("verified", "PX-10"))
        self.assertCountEqual(
            [(row["source_id"], row["observed_on"]) for row in target["evidence"]],
            [("LABEL-L", "2026-11-01"), ("RETURN-L", "2026-11-08")],
        )

    def test_neighboring_or_reported_model_cannot_identify_unknown_unit(self):
        result = agent.run_agent(self.query("P1", "P1-U"))
        target = result["target"]
        self.assertEqual(target["status"], "unknown")
        self.assertIsNone(target["model"])
        self.assertEqual(result["action_id"], "request_label")
        self.assertEqual(result["highlighted_observation_ids"], ["OBS-CALL-U"])

    def test_conflicting_labels_preserve_both_sources_and_withhold_model(self):
        report = agent.run_agent(self.query("P2", "P2-D"))
        target = report["target"]
        self.assertEqual(target["status"], "conflicting")
        self.assertIsNone(target["model"])
        self.assertCountEqual([row["source_id"] for row in target["evidence"]], ["LABEL-D1", "LABEL-D2"])
        self.assertEqual(report["action_id"], "request_label")

    def test_observation_after_snapshot_does_not_resolve_current_target(self):
        self.records["observations"].append({
            "id": "OBS-LATER", "unit_id": "P1-U", "model": "AFTER-CUTOFF",
            "kind": "model_label", "source_id": "NEXT-VISIT", "observed_on": "2026-12-02",
            "excerpt": "New evidence collected after the snapshot.",
        })
        result = self.query("P1", "P1-U")
        self.assertEqual(result["target"]["status"], "unknown")
        self.assertNotIn("AFTER-CUTOFF", json.dumps(result))

    def test_two_units_require_clarification(self):
        report = agent.run_agent(self.query("P1"))
        self.assertEqual(report["target"]["status"], "ambiguous_unit")
        self.assertCountEqual(report["target"]["candidate_unit_ids"], ["P1-L", "P1-U"])
        self.assertIsNone(report["target"]["model"])
        self.assertEqual(report["action_id"], "select_unit")

    def test_site_and_company_boundaries(self):
        report = self.query("P1", "E1-D")
        self.assertEqual(report["target"]["status"], "no_target_record")
        self.assertFalse(report["target"]["evidence"])
        self.assertNotIn("ELM-ONLY", json.dumps(report))
        with patch.object(agent, "model_review") as review:
            other = agent.run_agent(self.query(company="OTHER-CO"), live=True)
            review.assert_not_called()
        self.assertEqual(other["status"], "no_company_records")
        self.assertIsNone(other["area"])
        self.assertFalse(other["area_units"])
        self.assertFalse(other["models"])
        self.assertNotIn("PX-10", json.dumps(other))

    def test_zero_observations_for_appliance_type(self):
        report = self.query(equipment_type="Dishwasher")
        self.assertEqual(report["status"], "no_matching_equipment")
        self.assertEqual((report["unit_count"], report["site_count"], report["unknown_count"]), (0, 0, 0))
        self.assertFalse(report["models"])

    def test_untrusted_model_citations_fall_back_without_live_service(self):
        result = self.query("P1", "P1-U")
        for citation in ("FABRICATED", "OBS-ELM-LABEL", "OBS-LABEL-L"):
            with self.subTest(citation=citation):
                body = {"action_id": "request_label", "evidence_ids": [citation]}
                response = {"choices": [{"message": {"content": json.dumps(body)}}]}
                with patch.dict("os.environ", {
                    "REGIONAL_MODEL_URL": "http://localhost/test", "REGIONAL_MODEL_NAME": "stub"
                }, clear=True), patch.object(agent.request, "build_opener") as build:
                    build.return_value.open.return_value = io.BytesIO(json.dumps(response).encode())
                    output = agent.run_agent(result, live=True, question="What model should I expect?")
                self.assertEqual(output["execution_mode"], "local_fallback")
                self.assertIsNone(output["target"]["model"])
                self.assertEqual(output["highlighted_observation_ids"], ["OBS-CALL-U"])

    def test_cli_repeat_reads_leave_fixture_and_directory_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            program = root / AGENT.name
            fixture = root / "unseen-service-records.json"
            program.write_bytes(AGENT.read_bytes())
            fixture.write_text(json.dumps(self.records), encoding="utf-8")
            content = fixture.read_bytes()
            command = [sys.executable, "-B", str(program), "--dataset", str(fixture), "--company", "HOLDOUT-SERVICE",
                       "--area", "Pine Quay", "--type", "dryer", "--site", "P1", "--unit", "P1-U"]
            outputs = [subprocess.check_output(command, text=True, cwd=root) for _ in range(2)]
            self.assertEqual(outputs[0], outputs[1])
            result = json.loads(outputs[0])
            self.assertEqual(result["target"]["status"], "unknown")
            self.assertEqual(result["execution_mode"], "local_evidence")
            self.assertEqual(fixture.read_bytes(), content)
            self.assertEqual(set(root.iterdir()), {fixture, program})


if __name__ == "__main__":
    unittest.main()
