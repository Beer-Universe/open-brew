"""Conformance of the optional, recipe-wide brewing-water targets."""
import unittest
from copy import deepcopy
from pathlib import Path

from hybrid_conversion import ConversionError, current_to_rc1, current_to_rc2, rc_to_draft
from validate_open_brew import compile_plan, read_json, validate


FIXTURE = Path(__file__).resolve().parents[1] / "v1.0.0" / "open-brew-water-target-example.json"
AT = "before_grist_or_wort_contact"
IONS = ("calcium", "magnesium", "sodium", "chloride", "sulfate", "bicarbonate")


class WaterTargetTests(unittest.TestCase):
    def setUp(self):
        self.example = read_json(FIXTURE)
        self.plain = deepcopy(self.example)
        del self.plain["targets"]["water"]

    def recipe_with_water(self, **fields):
        recipe = deepcopy(self.plain)
        recipe["targets"]["water"] = {"at": AT, **fields}
        return recipe

    def assert_invalid(self, recipe):
        issues = validate(recipe)
        self.assertTrue(any(x["path"].startswith("/targets") for x in issues), issues)

    def test_existing_recipe_needs_no_water_fields(self):
        self.assertEqual(validate(self.plain), [])
        no_targets = deepcopy(self.plain)
        del no_targets["targets"]
        self.assertEqual(validate(no_targets), [])

    def test_complete_recipe_water_is_valid_and_does_not_change_plan(self):
        self.assertEqual(validate(self.example), [])
        self.assertEqual(compile_plan(self.example), compile_plan(self.plain))
        self.assertTrue(compile_plan(self.example)["events"])

    def test_each_of_six_ions_can_be_the_only_target_and_explicitly_zero(self):
        for name in IONS:
            with self.subTest(name=name):
                recipe = self.recipe_with_water(**{name: {"value": 0, "unit": "mg/L"}})
                self.assertEqual(validate(recipe), [])

    def test_alkalinity_is_an_independent_target(self):
        alk = {"value": 20.25, "unit": "mg/L as CaCO3"}
        self.assertEqual(validate(self.recipe_with_water(alkalinity=alk)), [])
        both = self.recipe_with_water(alkalinity=alk, bicarbonate={"value": 22.5, "unit": "mg/L"})
        self.assertEqual(validate(both), [])

    def test_negative_null_text_or_boolean_are_not_concentrations(self):
        for value in (-1, None, "20", True):
            with self.subTest(value=value):
                self.assert_invalid(self.recipe_with_water(sodium={"value": value, "unit": "mg/L"}))

    def test_units_do_not_hide_different_bases(self):
        for field, unit in (("bicarbonate", "mg/L as CaCO3"), ("alkalinity", "mg/L"),
                            ("calcium", "ppm"), ("chloride", "g/L")):
            with self.subTest(field=field, unit=unit):
                self.assert_invalid(self.recipe_with_water(**{field: {"value": 10, "unit": unit}}))

    def test_quantity_value_and_unit_are_required_and_unambiguous(self):
        for quantity in (None, {}, {"value": 0}, {"unit": "mg/L"}, {"value": 0, "unit": "mg/L", "ppm": 0}):
            with self.subTest(quantity=quantity):
                self.assert_invalid(self.recipe_with_water(sulfate=quantity))

    def test_water_requires_target_and_check_point(self):
        self.assert_invalid(self.recipe_with_water())
        for wrong in ("source_water", "mash", None):
            with self.subTest(wrong=wrong):
                recipe = self.recipe_with_water(calcium={"value": 40, "unit": "mg/L"})
                recipe["targets"]["water"]["at"] = wrong
                self.assert_invalid(recipe)
        no_at = self.recipe_with_water(calcium={"value": 40, "unit": "mg/L"})
        del no_at["targets"]["water"]["at"]
        self.assert_invalid(no_at)

    def test_no_treatment_measurement_owner_data_or_duplicated_volume(self):
        for field in ("pH", "mashPh", "hardness", "sulfateChlorideRatio", "source", "sourceProfileId",
                      "treatment", "additions", "dilution", "targetVolume", "sparge", "measured"):
            with self.subTest(field=field):
                self.assert_invalid(self.recipe_with_water(calcium={"value": 40, "unit": "mg/L"}, **{field: 2}))

    def test_non_interoperable_numbers_fail_closed(self):
        for value in (float("inf"), 9007199254740992):
            with self.subTest(value=value):
                self.assert_invalid(self.recipe_with_water(sodium={"value": value, "unit": "mg/L"}))

    def test_legacy_exports_reject_water_targets(self):
        with self.assertRaises(ConversionError) as attempt:
            rc_to_draft(self.example)
        self.assertEqual(attempt.exception.issues[0]["code"], "unsupported_water_target")
        self.assertEqual(attempt.exception.issues[0]["path"], "/targets/water")
        for convert in (current_to_rc1, current_to_rc2):
            with self.subTest(convert=convert.__name__):
                self.assertTrue(convert(self.plain)["openBrewVersion"].startswith("1.0.0-rc."))
                with self.assertRaises(ConversionError) as failure:
                    convert(self.example)
                self.assertTrue(any(e["path"].startswith("/targets") for e in failure.exception.issues))
        self.assertNotIn("water", rc_to_draft(self.plain)["targets"])


if __name__ == "__main__":
    unittest.main()
