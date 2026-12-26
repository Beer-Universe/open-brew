"""Cross-feature checks for the single, unreleased 1.0.0 contract."""
import unittest

from hybrid_conversion import ConversionError, current_to_rc1, current_to_rc2, rc_to_draft
from validate_open_brew import SCHEMA, compile_plan, read_json, validate


class CombinedContractTests(unittest.TestCase):
    def setUp(self):
        self.recipe = read_json(SCHEMA.parent / "open-brew-1-0-0.mash-temperature-packaging.example.json")
        self.water = read_json(SCHEMA.parent / "open-brew-water-target-example.json")["targets"]["water"]
        self.recipe.setdefault("targets", {})["water"] = self.water
        self.mash = self.recipe["process"][0]
        self.mash["grist"][0]["material"] = "malt"
        self.mash["grist"][0]["diastaticPower"] = {"value": 250, "unit": "WK"}
        self.packaging = next(p for p in self.recipe["process"] if p["phase"] == "packaging")
        self.packaging["cultures"] = [
            {"name": "Bottle culture", "quantity": {"value": 1, "unit": "g"},
             "manufacturer": "Example laboratory", "form": "dry",
             "strainRef": {"system": "org.example.strains", "id": "0001"}}]

    def test_features_coexist_and_compile_without_dropping_intent(self):
        self.assertEqual(validate(self.recipe), [])
        plan = compile_plan(self.recipe)
        self.assertEqual(plan["errors"], [])
        self.assertIn("packaging_requires_profile", {b["code"] for b in plan["executionBlockers"]})
        self.assertIn("mash_temperature_profile_required", {b["code"] for b in plan["executionBlockers"]})
        grist = next(e for e in plan["events"] if e.get("group") == "grist")
        self.assertEqual(grist["diastaticPower"], self.mash["grist"][0]["diastaticPower"])
        culture = next(e for e in plan["events"] if e.get("name") == "Bottle culture")
        self.assertEqual(culture["strainRef"]["id"], "0001")
        self.assertEqual(culture["form"], "dry")
        package = next(e for e in plan["events"] if e.get("phase") == "packaging")
        self.assertEqual(package["carbonation"], self.packaging["carbonation"])
        self.assertTrue(any(e.get("afterPackaging") for e in plan["events"]))
        self.assertEqual(self.recipe["targets"]["water"], self.water)

    def test_legacy_downcast_never_drops_combined_features(self):
        for converter in (current_to_rc1, current_to_rc2, rc_to_draft):
            with self.subTest(converter=converter.__name__):
                with self.assertRaises(ConversionError):
                    converter(self.recipe)


if __name__ == "__main__":
    unittest.main()
