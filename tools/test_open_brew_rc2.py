from copy import deepcopy
from decimal import Decimal
import unittest

from jsonschema import Draft202012Validator

from hybrid_conversion import ConversionError, rc1_to_rc2, rc2_to_rc1, rc_to_draft
from test_open_brew import example, q
from validate_open_brew import RC2_SCHEMA, RC2_VERSION, SCHEMA, compile_plan, read_json, ticks, validate


def draft(name):
    return read_json(RC2_SCHEMA.parent / (name + ".example.json"))


class MashTransitionTests(unittest.TestCase):
    def setUp(self):
        self.recipe = draft("decoction-single")
        self.mash = self.recipe["process"][0]
        self.transition = self.mash["rests"][1]["transition"]

    def check_error(self, code, path, recipe=None):
        errors = validate(self.recipe if recipe is None else recipe)
        self.assertIn((code, path), {(e["code"], e["path"]) for e in errors}, errors)

    def test_schema_portable_and_scope_exact(self):
        rc1 = read_json(SCHEMA)
        rc2 = read_json(RC2_SCHEMA)
        Draft202012Validator.check_schema(rc2)
        rc2["title"] = rc1["title"]
        rc2["properties"]["openBrewVersion"] = rc1["properties"]["openBrewVersion"]
        del rc2["$defs"]["mashTransition"]
        for target in ("mashRest", "mashOut"):
            del rc2["$defs"][target]["properties"]["transition"]
        self.assertEqual(rc2, rc1)

    def test_examples_are_valid_and_use_distinct_draws(self):
        expected = {
            "decoction-single": ["decoction"],
            "decoction-double": ["decoction", "decoction"],
            "decoction-mash-out": ["infusion", "decoction"],
        }
        for name, methods in expected.items():
            with self.subTest(name=name):
                x = draft(name)
                self.assertEqual(validate(x), [])
                plan = compile_plan(x)
                self.assertEqual(plan["errors"], [])
                self.assertEqual(
                    [e["method"] for e in plan["events"] if e["kind"] == "mashTransition"],
                    methods,
                )
                self.assertEqual(
                    [e["phase"] for e in plan["events"] if e["kind"] == "phase"],
                    ["mash", "boil", "fermentation"],
                )
                self.assertEqual(
                    [e["code"] for e in plan["executionBlockers"]],
                    ["mash_transition_requires_profile"] * len(methods),
                )

    def test_main_and_portion_holds_stay_separate(self):
        events = compile_plan(self.recipe)["events"]
        t = next(e for e in events if e["kind"] == "mashTransition")
        main = events[events.index(t) + 1]
        self.assertEqual(main["kind"], "rest")
        self.assertEqual(main["temperature"], q(72, "°C"))
        self.assertEqual(main["durationMicros"], ticks(q(20, "min")))
        self.assertEqual(t["targetTemperature"], main["temperature"])
        self.assertEqual(t["portionRests"], [{"temperature": q(70, "°C"), "durationMicros": ticks(q(10, "min"))}])
        self.assertEqual(t["boilDurationMicros"], ticks(q(15, "min")))
        self.assertNotIn("durationMicros", t)
        self.assertNotIn("consistency", t)
        self.assertNotIn("water", t)

    def test_infusion_is_fresh_water_thin_decoction_is_not(self):
        x = draft("decoction-mash-out")
        i, d = [e for e in compile_plan(x)["events"] if e["kind"] == "mashTransition"]
        self.assertEqual((i["water"], i["waterTemperature"]), (q(4, "L"), q(95, "°C")))
        self.assertEqual((d["portion"], d["consistency"]), (q(6, "L"), "thin"))
        self.assertNotIn("water", d)
        self.assertEqual(d["path"], "/process/0/mashOut/transition")
        self.assertEqual(d["targetTemperature"], q(76, "°C"))

    def test_from_existing_mash_even_before_first_documented_hold(self):
        self.mash["rests"].pop(0)
        self.assertEqual(validate(self.recipe), [])
        self.mash.pop("grist")
        self.recipe["process"][1]["fermentables"] = [
            {"name": "Later malt extract", "quantity": q(2, "kg"), "timing": {"afterStart": q(0, "min")}},
        ]
        self.check_error("decoction_without_mash_material", "/process/0/rests/0/transition/portion")

    def test_earlier_fermentable_but_not_target_hold_supplies_mash(self):
        self.mash.pop("grist")
        other = {"name": "Grist", "quantity": q(2, "kg"), "timing": {"afterStart": q(0, "min")}}
        self.mash["rests"][1]["fermentables"] = [other]
        self.check_error("decoction_without_mash_material", "/process/0/rests/1/transition/portion")
        self.mash["rests"][0]["fermentables"] = self.mash["rests"][1].pop("fermentables")
        self.assertEqual(validate(self.recipe), [])

    def test_decoction_cannot_be_fresh_water(self):
        self.transition["water"] = q(2, "L")
        self.check_error("schema", "/process/0/rests/1/transition")
        del self.transition["water"]
        self.transition["consistency"] = "water"
        self.check_error("schema", "/process/0/rests/1/transition/consistency")

    def test_unknown_method_and_misplaced_transition_rejected(self):
        self.transition["method"] = "blend"
        self.check_error("schema", "/process/0/rests/1/transition")
        self.transition["method"] = "decoction"
        self.recipe["process"][1]["transition"] = self.transition
        self.check_error("schema", "/process/1")

    def test_requires_draw_volume_and_declared_boil_hold(self):
        self.transition["portion"] = q(2, "kg")
        self.check_error("schema", "/process/0/rests/1/transition/portion/unit")
        self.transition["portion"] = q(0, "L")
        self.check_error("schema", "/process/0/rests/1/transition/portion/value")
        self.transition["portion"] = q(500, "mL")
        del self.transition["boilDuration"]
        self.check_error("schema", "/process/0/rests/1/transition")
        self.transition["boilDuration"] = q(0, "s")
        self.assertEqual(validate(self.recipe), [])

    def test_boil_and_portion_rest_time_precision(self):
        self.transition["boilDuration"] = q(0.0000001, "s")
        self.check_error("time_precision", "/process/0/rests/1/transition/boilDuration")
        self.transition["boilDuration"] = q(1, "s")
        self.transition["rests"][0]["duration"] = q(104250, "d")
        self.check_error("time_precision", "/process/0/rests/1/transition/rests/0/duration")

    def test_decoction_is_not_a_wort_boil(self):
        self.recipe["process"].pop(1)
        self.assertEqual(validate(self.recipe), [])
        self.recipe["postBoilHopContact"] = {"duration": q(5, "min")}
        self.check_error("post_boil_without_boil", "/postBoilHopContact")

    def test_rc1_same_schema_fixtures_unchanged_and_versions_strict(self):
        rc1_schema = read_json(SCHEMA)
        rc2_schema = read_json(RC2_SCHEMA)
        for name in ("example.min", "example", "staged-fermentation", "kettle-sour.example"):
            x = example(name)
            upgraded = rc1_to_rc2(x)
            self.assertEqual(upgraded["openBrewVersion"], RC2_VERSION)
            self.assertEqual(validate(x), [])
            self.assertEqual(validate(upgraded, rc2_schema), [])
            self.assertEqual(rc2_to_rc1(upgraded), x)
            self.assertTrue(validate(x, rc2_schema))
            self.assertTrue(validate(upgraded, rc1_schema))
        self.recipe["openBrewVersion"] = "1.0.0-rc.1"
        self.check_error("schema", "/process/0/rests/1")

    def test_version_marker_upgrade_preserves_opaque_numbers_and_data(self):
        x = example("example.min")
        x["extensions"] = {"example.exact": {"huge": 9007199254740993901, "exp": Decimal("1e999")}}
        original = deepcopy(x)
        changed = rc1_to_rc2(x)
        self.assertEqual(x, original)
        self.assertEqual(rc2_to_rc1(changed), original)

    def test_downgrade_and_flat_export_fail_closed_for_both_methods(self):
        for converter in (rc2_to_rc1, rc_to_draft):
            for name in ("decoction-single", "decoction-mash-out"):
                with self.subTest(converter=converter.__name__, name=name):
                    with self.assertRaises(ConversionError) as err:
                        converter(draft(name))
                    self.assertEqual(err.exception.issues[0]["code"], "unsupported_mash_transition")
                    self.assertTrue(err.exception.issues[0]["path"].endswith("/transition"))
            no_infusion = draft("decoction-mash-out")
            del no_infusion["process"][0]["rests"][1]["transition"]
            with self.assertRaisesRegex(ConversionError, "/process/0/mashOut/transition"):
                converter(no_infusion)

    def test_no_transition_rc2_flat_export_is_same_as_rc1(self):
        x = example("example.min")
        self.assertEqual(rc_to_draft(rc1_to_rc2(x)), rc_to_draft(x))


if __name__ == "__main__":
    unittest.main()
