from copy import deepcopy
from decimal import Decimal
from hashlib import sha1
import unittest

from jsonschema import Draft202012Validator

from hybrid_conversion import (
    ConversionError, FLAT_SCHEMA, draft_to_rc, flat_to_current, rc1_to_rc2, rc2_to_rc1,
    rc1_to_current, rc2_to_current, current_to_rc1, current_to_rc2, rc_to_draft,
)
from test_open_brew import example, flat, q
from validate_open_brew import RC1_SCHEMA, RC2_SCHEMA, RC1_VERSION, RC2_VERSION, SCHEMA, VERSION, compile_plan, read_json, ticks, validate


def draft(name):
    return read_json(SCHEMA.parent / ("open-brew-1-0-0." + name + ".example.json"))


class MashTransitionTests(unittest.TestCase):
    def setUp(self):
        self.recipe = draft("decoction-single")
        self.mash = self.recipe["process"][0]
        self.transition = self.mash["rests"][1]["transition"]

    def check_error(self, code, path, recipe=None):
        errors = validate(self.recipe if recipe is None else recipe)
        self.assertIn((code, path), {(e["code"], e["path"]) for e in errors}, errors)

    def test_schema_portable_and_grouped_rc2_fields_retained(self):
        current = read_json(SCHEMA)
        rc2 = read_json(RC2_SCHEMA)
        Draft202012Validator.check_schema(current)
        self.assertEqual(current["properties"]["openBrewVersion"]["const"], VERSION)
        old=rc2["$defs"]["mashTransition"]
        new=deepcopy(current["$defs"]["mashTransition"])
        new["oneOf"]=[case for case in new["oneOf"] if case["properties"]["method"]["const"] in ("decoction","infusion")]
        self.assertEqual(old,new)
        for name in ("mashRest","mashOut"):
            self.assertTrue(all(current["$defs"][name]["properties"][k]==v for k,v in rc2["$defs"][name]["properties"].items()))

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

    def test_explicit_sugar_and_extract_do_not_supply_decoction_mash(self):
        for consistency in (None, "thick", "thin"):
            for materials in (("sugar",), ("extract",), ("sugar", "extract")):
                with self.subTest(consistency=consistency, materials=materials):
                    x = deepcopy(self.recipe)
                    mash=x["process"][0]
                    mash["grist"]=[{"name":kind,"material":kind,"quantity":q(1,"kg")} for kind in materials]
                    transition=mash["rests"][1]["transition"]
                    if consistency is not None:transition["consistency"]=consistency
                    self.check_error("decoction_without_mash_material", "/process/0/rests/1/transition/portion", x)
        # A known non-grain sugar/extract dose does not count merely because it was added in a prior rest.
        self.mash["grist"]=[{"name":"Sugar","material":"sugar","quantity":q(1,"kg")}]
        self.mash["rests"][0]["fermentables"]=[
            {"name":"Malt extract","material":"extract","quantity":q(1,"kg"),"timing":{"afterStart":q(0,"min")}}]
        self.check_error("decoction_without_mash_material", "/process/0/rests/1/transition/portion")

    def test_explicit_later_grain_enables_only_subsequent_decoction(self):
        self.mash["grist"]=[{"name":"Sugar","material":"sugar","quantity":q(1,"kg")}]
        for material in ("grain","malt"):
            with self.subTest(material=material):
                x=deepcopy(self.recipe);mash=x["process"][0]
                addition={"name":material,"material":material,"quantity":q(2,"kg"),"timing":{"afterStart":q(0,"min")}}
                mash["rests"][1]["fermentables"]=[addition]
                self.check_error("decoction_without_mash_material", "/process/0/rests/1/transition/portion", x)
                mash["rests"][0]["fermentables"]=mash["rests"][1].pop("fermentables")
                self.assertEqual(validate(x),[])

    def test_unclassified_and_adjunct_still_conservatively_allow_decoction(self):
        for material in (None,"adjunct","malt","grain"):
            with self.subTest(material=material):
                x=deepcopy(self.recipe)
                addition={"name":"Possible mash material","quantity":q(2,"kg")}
                if material is not None:addition["material"]=material
                x["process"][0]["grist"]=[
                    {"name":"Sugar","material":"sugar","quantity":q(1,"kg")},addition]
                self.assertEqual(validate(x),[])

    def test_mash_out_decoction_requires_material_beyond_known_sugar_extract(self):
        self.mash["grist"]=[{"name":"Extract","material":"extract","quantity":q(1,"kg")}]
        self.mash["mashOut"]={"temperature":q(76,"°C"),"transition":self.mash["rests"][1].pop("transition")}
        self.check_error("decoction_without_mash_material", "/process/0/mashOut/transition/portion")
        self.mash["rests"][1]["fermentables"]=[
            {"name":"Malt","material":"malt","quantity":q(1,"kg"),"timing":{"afterStart":q(0,"min")}}]
        self.assertEqual(validate(self.recipe),[])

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

    def test_current_examples_and_explicit_historical_translations(self):
        rc1_schema = read_json(RC1_SCHEMA)
        rc2_schema = read_json(RC2_SCHEMA)
        for name in ("example.min", "example", "staged-fermentation", "kettle-sour.example"):
            x = example(name)
            rc1 = current_to_rc1(x)
            rc2 = current_to_rc2(x)
            self.assertEqual(x["openBrewVersion"], VERSION)
            self.assertEqual(rc1["openBrewVersion"], RC1_VERSION)
            self.assertEqual(rc2["openBrewVersion"], RC2_VERSION)
            self.assertEqual(validate(x), [])
            self.assertEqual(validate(rc1, rc1_schema), [])
            self.assertEqual(validate(rc2, rc2_schema), [])
            self.assertEqual(rc1_to_current(rc1), x)
            self.assertEqual(rc2_to_current(rc2), x)
            self.assertEqual(rc1_to_rc2(rc1), rc2)
            self.assertEqual(rc2_to_rc1(rc2), rc1)
            self.assertTrue(validate(rc1))
            self.assertTrue(validate(rc2))
            self.assertTrue(validate(x, rc2_schema))
        self.recipe["openBrewVersion"] = RC1_VERSION
        errors = validate(self.recipe, rc1_schema)
        self.assertIn(("schema", "/process/0/rests/1"), {(e["code"], e["path"]) for e in errors})

    def test_rc2_decoction_kept_exactly_by_explicit_import(self):
        rc2 = current_to_rc2(self.recipe)
        self.assertEqual(rc2_to_current(rc2), self.recipe)
        with self.assertRaisesRegex(ConversionError, "unsupported_mash_transition"):
            current_to_rc1(self.recipe)
        with self.assertRaisesRegex(ConversionError, "unsupported_mash_transition"):
            rc2_to_rc1(rc2)

    def test_historical_schema_pins_exact_bytes(self):
        for path, expected in (
            (FLAT_SCHEMA, "1c60a49849c7c3e3f0028b66c364aef6f734f674"),
            (RC1_SCHEMA, "caff813f844b2c9457624f9430e2dead21a9e4f8"),
            (RC2_SCHEMA, "cb0e80e9a8045cc3a24bf931ee4686095821e324"),
        ):
            data = path.read_bytes()
            self.assertEqual(sha1(f"blob {len(data)}\0".encode()+data).hexdigest(), expected)

    def test_shared_version_marker_does_not_choose_importer(self):
        historical = flat("min")
        self.assertEqual(historical["openBrewVersion"], VERSION)
        self.check_error("legacy_draft", "", historical)
        fixed_shape = {"openBrewVersion": VERSION, "name": {"de": "Frühere Form"}, "mash": {}}
        self.check_error("legacy_draft", "", fixed_shape)
        for wrong in (fixed_shape, self.recipe):
            with self.assertRaisesRegex(ConversionError, "unsupported_source_format"):
                flat_to_current(wrong)
        for mixed in ({**self.recipe, "steps": historical["steps"]},
                      {**historical, "info": self.recipe["info"]}):
            self.check_error("ambiguous_format", "", mixed)
            with self.assertRaisesRegex(ConversionError, "unsupported_source_format"):
                flat_to_current(mixed)
        self.assertEqual(validate(flat_to_current(historical)), [])
        self.assertTrue(validate(draft_to_rc(historical)))
        self.assertEqual(validate(self.recipe), [])

    def test_importers_do_not_accept_edited_source_schema(self):
        loose = read_json(FLAT_SCHEMA)
        loose["additionalProperties"] = True
        with self.assertRaisesRegex(ConversionError, "unsupported_schema_pin"):
            flat_to_current(flat("min"), loose)
        loose = read_json(SCHEMA)
        loose["additionalProperties"] = True
        with self.assertRaisesRegex(ConversionError, "unsupported_schema_pin"):
            rc_to_draft(example("example.min"), hybrid_schema=loose)

    def test_version_marker_upgrade_preserves_opaque_numbers_and_data(self):
        x = example("example.min")
        x["extensions"] = {"example.exact": {"huge": 9007199254740993901, "exp": Decimal("1e999")}}
        original = deepcopy(x)
        changed = current_to_rc2(x)
        self.assertEqual(x, original)
        self.assertEqual(rc2_to_current(changed), original)
        self.assertEqual(rc1_to_current(current_to_rc1(x)), original)

    def test_downgrade_and_flat_export_fail_closed_for_both_methods(self):
        for converter in (current_to_rc1, rc_to_draft):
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

    def test_no_transition_historical_flat_export_is_same_as_current(self):
        x = example("example.min")
        self.assertEqual(rc_to_draft(current_to_rc1(x), hybrid_schema=read_json(RC1_SCHEMA)), rc_to_draft(x))
        self.assertEqual(rc_to_draft(current_to_rc2(x), hybrid_schema=read_json(RC2_SCHEMA)), rc_to_draft(x))
        with self.assertRaises(ConversionError):
            rc_to_draft(current_to_rc2(x))


if __name__ == "__main__":
    unittest.main()
