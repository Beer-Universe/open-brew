from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from validate_open_brew import ROOT, read_json, validate

BASE = ROOT / "v1.0.0"
CASES = sorted(BASE.glob("*.json"))

class RecipeContract(unittest.TestCase):
    def setUp(self):
        self.sample = read_json(BASE / "open-brew-1-0-0.example.json")

    def test_three_fixtures_and_native_roundtrip(self):
        recipes = [p for p in CASES if not p.name.endswith(".schema.json")]
        self.assertEqual(len(recipes), 3)
        for path in recipes:
            with self.subTest(path=path):
                data = read_json(path)
                self.assertEqual(validate(data), [])
                self.assertEqual(json.loads(json.dumps(data, ensure_ascii=False)), data)

    def test_fractional_mash_water_and_sparge(self):
        self.assertEqual(self.sample["steps"][0]["waterTemperature"]["value"], 53.3)
        self.assertEqual(self.sample["steps"][3]["water"]["value"], 13.6)
        self.assertEqual(validate(self.sample), [])

    def test_missing_hop_weight_reports_nested_path(self):
        del self.sample["steps"][4]["additions"][0]["quantity"]
        self.assertTrue(any("quantity" in e["message"] and e["path"].startswith("/steps/4/additions") for e in validate(self.sample)))

    def test_wrong_unit_and_zero_weight(self):
        for quantity in ({"value": 20, "unit": "L"}, {"value": 0, "unit": "g"}):
            with self.subTest(quantity=quantity):
                data = deepcopy(self.sample)
                data["steps"][4]["additions"][0]["quantity"] = quantity
                self.assertTrue(validate(data))

    def test_duration_and_anchor_limits(self):
        data = deepcopy(self.sample)
        data["steps"][6]["additions"][0]["timing"]["offset"]["value"] = 21
        self.assertIn("addition_outside_step", [e["code"] for e in validate(data)])
        self.sample["steps"][4]["additions"][0]["timing"]["anchor"] = "step_end"
        self.assertIn("untimed_step", [e["code"] for e in validate(self.sample)])

    def test_phase_order(self):
        self.sample["steps"][3], self.sample["steps"][4] = self.sample["steps"][4], self.sample["steps"][3]
        self.assertIn("phase_order", [e["code"] for e in validate(self.sample)])

    def test_versions_and_legacy_draft(self):
        self.sample["openBrewVersion"] = "2.0.0"
        self.assertTrue(validate(self.sample))
        self.assertEqual(validate({"openBrewVersion": "1.0.0", "info": {}, "brew": {}})[0]["code"], "legacy_draft")

    def test_author_contact_fields_not_in_portable_core(self):
        self.sample["author"] = {"displayName": "Example", "phone": "test"}
        self.assertTrue(validate(self.sample))

    def test_timestamp_format(self):
        self.sample["createdAt"] = "not-a-timestamp"
        self.assertTrue(validate(self.sample))

    def test_at_least_one_fermentable_and_culture(self):
        for kind in ("fermentable", "culture"):
            data = deepcopy(self.sample)
            for step in data["steps"]:
                if "additions" in step:
                    step["additions"] = [a for a in step["additions"] if a["kind"] != kind]
            self.assertTrue(validate(data))

    def test_liquid_culture_is_a_volume_not_an_estimated_weight(self):
        self.sample["steps"][-1]["additions"][0]["quantity"] = {"value": 0.125, "unit": "L"}
        self.assertEqual(validate(self.sample), [])

    def test_strict_json_input(self):
        with TemporaryDirectory() as loc:
            file = Path(loc) / "input.json"
            for bad in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":1e999}'):
                file.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    read_json(file)

if __name__ == "__main__":
    unittest.main()
