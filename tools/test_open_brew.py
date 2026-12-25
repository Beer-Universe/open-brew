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

    def test_single_hot_cast_out_checkpoint(self):
        self.assertEqual(self.sample["batch"]["at"], "post_boil_hot")
        hot = deepcopy(self.sample)
        legacy = deepcopy(self.sample)
        legacy["batch"]["at"] = "into_fermenter"
        self.assertEqual(validate(hot), [])
        self.assertTrue(any(e["path"] == "/batch/at" for e in validate(legacy)))
        # Validation preserves values and does not infer a conversion.
        original = deepcopy(legacy)
        self.assertTrue(any(e["path"] == "/batch/at" for e in validate(legacy)))
        self.assertEqual(legacy, original)
        for invalid in ("pre_boil", "packaged", "", None):
            data = deepcopy(hot)
            data["batch"]["at"] = invalid
            self.assertTrue(any(e["path"] == "/batch/at" for e in validate(data)))
        missing = deepcopy(hot)
        del missing["batch"]["at"]
        self.assertTrue(any(e["path"] == "/batch" for e in validate(missing)))
        extra = deepcopy(hot)
        extra["batch"]["fermenterVolume"] = {"value": 18, "unit": "L"}
        self.assertTrue(any(e["path"] == "/batch" for e in validate(extra)))

    def test_fractional_first_rest_and_sparge(self):
        self.assertNotIn("waterTemperature", self.sample["steps"][0])
        self.assertEqual(self.sample["steps"][1]["temperature"]["value"], 50.3)
        self.assertEqual(self.sample["steps"][3]["water"]["value"], 13.6)
        self.assertEqual(validate(self.sample), [])

    def test_strike_water_temperature_is_not_a_core_field(self):
        self.sample["steps"][0]["waterTemperature"] = {"value": 53.3, "unit": "°C"}
        self.assertTrue(any("waterTemperature" in e["message"] and e["path"] == "/steps/0"
                            for e in validate(self.sample)))
        del self.sample["steps"][0]["waterTemperature"]
        self.assertEqual(validate(self.sample), [])

    def test_mash_water_and_first_rest_temperature_remain_required(self):
        for index, field in ((0, "water"), (1, "temperature"), (3, "water")):
            with self.subTest(index=index, field=field):
                data = deepcopy(self.sample)
                del data["steps"][index][field]
                self.assertTrue(any(field in e["message"] and e["path"] == f"/steps/{index}"
                                    for e in validate(data)))

    def test_optional_sparge_temperature_and_hop_harvest_year(self):
        del self.sample["steps"][3]["temperature"]
        hop = next(a for step in self.sample["steps"] for a in step.get("additions", []) if a["kind"] == "hop")
        self.assertEqual(validate(self.sample), [])
        hop["harvestYear"] = 2025
        self.assertEqual(validate(self.sample), [])
        for bad in (1899, 10000, 2025.5, "2025", None):
            hop["harvestYear"] = bad
            self.assertTrue(validate(self.sample))
        del hop["harvestYear"]
        malt = next(a for step in self.sample["steps"] for a in step.get("additions", []) if a["kind"] == "fermentable")
        malt["harvestYear"] = 2025
        self.assertTrue(validate(self.sample))

    def test_optional_summary_and_target_metrics(self):
        self.sample["description"] = {"en": "Existing longer brewing notes"}
        self.assertEqual(validate(self.sample), [])
        self.sample["summary"] = {"en": "Short sensory overview", "de": "Mild und fruchtig"}
        self.sample["targets"] = {
            "finalGravity": {"value": 1.012, "unit": "SG"},
            "carbonation": {"value": 5.2, "unit": "g/L"},
        }
        self.assertEqual(validate(self.sample), [])
        for bad in ({"en": " "}, {"en": "x" * 1001}, {"English": "text"}, "Not localized", {}):
            with self.subTest(summary=bad):
                data = deepcopy(self.sample)
                data["summary"] = bad
                self.assertTrue(any(e["path"].startswith("/summary") for e in validate(data)))
        for key, quantity in (
            ("finalGravity", {"value": 0.899, "unit": "SG"}),
            ("finalGravity", {"value": 1.301, "unit": "SG"}),
            ("finalGravity", {"value": 1.012, "unit": "°P"}),
            ("carbonation", {"value": -1, "unit": "g/L"}),
            ("carbonation", {"value": 5.2, "unit": "g"}),
        ):
            with self.subTest(key=key, quantity=quantity):
                data = deepcopy(self.sample)
                data["targets"][key] = quantity
                self.assertTrue(any(e["path"].startswith("/targets/" + key) for e in validate(data)))
        self.sample["targets"]["finalGravity"]["value"] = 0.9
        self.sample["targets"]["carbonation"]["value"] = 0
        self.assertEqual(validate(self.sample), [])

    def test_mash_out_optional_hold_and_order(self):
        phase = {"kind": "mash_out", "temperature": {"value": 78, "unit": "°C"}}
        self.sample["steps"].insert(3, phase)
        self.assertEqual(validate(self.sample), [])
        phase["duration"] = {"value": 5, "unit": "min"}
        self.assertEqual(validate(self.sample), [])
        for field in ("temperature",):
            data = deepcopy(self.sample)
            del data["steps"][3][field]
            self.assertTrue(any(e["path"] == "/steps/3" and field in e["message"]
                                for e in validate(data)))
        for field, value in (("additions", []), ("duration", {"value": 0, "unit": "min"}),
                             ("temperature", {"value": 78, "unit": "°F"})):
            with self.subTest(field=field):
                data = deepcopy(self.sample)
                data["steps"][3][field] = value
                self.assertTrue(any(e["path"].startswith("/steps/3") for e in validate(data)))
        for misplaced in (1, 5):
            data = deepcopy(self.sample)
            moved = data["steps"].pop(3)
            data["steps"].insert(misplaced, moved)
            self.assertIn("phase_order", [e["code"] for e in validate(data)])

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

    def test_hot_contact_without_whirlpool_and_explicit_zero(self):
        self.sample["steps"] = [s for s in self.sample["steps"] if s["kind"] != "whirlpool"]
        self.assertEqual(validate(self.sample), [])
        self.sample["postBoilHopContact"]["duration"]["value"] = 0
        self.assertEqual(validate(self.sample), [])
        self.sample["postBoilHopContact"]["duration"]["value"] = -1
        self.assertTrue(any(e["path"] == "/postBoilHopContact/duration/value" for e in validate(self.sample)))

    def test_hot_contact_requires_a_boil_and_valid_temperature(self):
        data = deepcopy(self.sample)
        data["steps"] = [s for s in data["steps"] if s["kind"] != "boil"]
        self.assertIn("post_boil_without_boil", [e["code"] for e in validate(data)])
        self.sample["postBoilHopContact"]["endTemperature"]["unit"] = "°F"
        self.assertTrue(any(e["path"].startswith("/postBoilHopContact/endTemperature/") for e in validate(self.sample)))

    def test_step_description_and_optional_malt_color(self):
        self.assertEqual(validate(self.sample), [])
        data = deepcopy(self.sample)
        data["steps"][1]["description"] = "This must be a language map."
        self.assertTrue(any(e["path"] == "/steps/1/description" for e in validate(data)))
        self.sample["steps"][0]["additions"][0]["maltColor"]["unit"] = "SRM"
        self.assertTrue(any(e["path"].startswith("/steps/0/additions/0/maltColor/") for e in validate(self.sample)))

    def test_field_reference_covers_all_schema_fields(self):
        def fields(node):
            if isinstance(node, dict):
                for name, spec in node.get("properties", {}).items():
                    yield name, spec.get("description")
                for child in node.values():
                    yield from fields(child)
            elif isinstance(node, list):
                for child in node:
                    yield from fields(child)
        doc = (BASE / "FIELDS.md").read_text(encoding="utf-8")
        for name, description in set(fields(read_json(BASE / "open-brew-1-0-0.schema.json"))):
            with self.subTest(field=name):
                self.assertTrue(description)
                self.assertIn(f"`{name}`", doc)

if __name__ == "__main__":
    unittest.main()
