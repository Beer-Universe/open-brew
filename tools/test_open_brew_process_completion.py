from copy import deepcopy
import unittest

from hybrid_conversion import ConversionError, current_to_rc1, current_to_rc2, rc_to_draft
from test_open_brew import example, q
from validate_open_brew import compile_plan, ticks, validate


class ProcessCompletionTests(unittest.TestCase):
    def setUp(self):
        self.recipe = example("mash-temperature-packaging.example")
        self.mash = self.recipe["process"][0]
        self.pack = next(p for p in self.recipe["process"] if p["phase"] == "packaging")
        self.pi = self.recipe["process"].index(self.pack)

    def check_error(self, code, path, recipe=None):
        errors = validate(self.recipe if recipe is None else recipe)
        self.assertIn((code, path), {(e["code"], e["path"]) for e in errors}, errors)

    def test_examples_are_optional_meaningful_process_details(self):
        for name in ("mash-temperature-packaging.example", "extract.example", "partial-mash.example", "example.min"):
            with self.subTest(name=name):
                self.assertEqual(validate(example(name)), [])

    def test_ramp_hold_and_end_temperature_are_separate(self):
        plan = compile_plan(self.recipe)
        self.assertEqual(plan["errors"], [])
        rests = [e for e in plan["events"] if e["kind"] == "rest"]
        self.assertEqual(rests[0]["endTemperature"], q(62, "°C"))
        self.assertNotIn("rampDurationMicros", rests[0])
        self.assertEqual(rests[1]["rampDurationMicros"], ticks(q(8, "min")))
        self.assertEqual(rests[1]["durationMicros"], ticks(q(20, "min")))
        self.assertEqual(rests[1]["endTemperature"], q(71, "°C"))
        event = next(e for e in plan["events"] if e["kind"] == "mashTransition")
        self.assertEqual(event["method"], "directHeat")
        self.assertNotIn("water", event)
        out = next(e for e in plan["events"] if e["kind"] == "mashOut")
        self.assertEqual(out["rampDurationMicros"], ticks(q(5, "min")))
        self.assertIsNone(out["durationMicros"])
        self.assertIn("mash_temperature_profile_required", [b["code"] for b in plan["executionBlockers"]])

    def test_decoction_ramp_may_overlap_local_preparation(self):
        x = example("decoction-single.example")
        rest = x["process"][0]["rests"][1]
        rest["rampDuration"] = q(10, "min")
        self.assertEqual(validate(x), [])
        events = compile_plan(x)["events"]
        tx = next(e for e in events if e["kind"] == "mashTransition")
        hold = next(e for e in events if e["kind"] == "rest" and "rampDurationMicros" in e)
        self.assertEqual(hold["rampDurationMicros"], ticks(q(10, "min")))
        self.assertEqual(tx["boilDurationMicros"], ticks(q(15, "min")))
        self.assertNotIn("durationMicros", tx)

    def test_cooling_end_and_explicit_zero_ramp_are_valid(self):
        rest = self.mash["rests"][1]
        rest["rampDuration"] = q(0, "s")
        self.assertEqual(validate(self.recipe), [])
        del rest["transition"]
        self.assertEqual(validate(self.recipe), [])
        rest["rampDuration"] = q(0.0000001, "s")
        self.check_error("time_precision", "/process/0/rests/1/rampDuration")

    def test_end_temperature_has_hold_dependency(self):
        self.mash["mashOut"]["endTemperature"] = q(75, "°C")
        self.check_error("schema", "/process/0/mashOut")
        self.mash["mashOut"]["duration"] = q(5, "min")
        self.assertEqual(validate(self.recipe), [])

    def test_ramp_not_a_postboil_field(self):
        self.recipe["process"][1]["rampDuration"] = q(5, "min")
        self.check_error("schema", "/process/1")

    def test_direct_heat_does_not_invent_fresh_water(self):
        self.mash["rests"][1]["transition"]["water"] = q(1, "L")
        self.check_error("schema", "/process/0/rests/1/transition")

    def test_packaging_checkpoint_and_target_independent(self):
        plan = compile_plan(self.recipe)
        self.assertEqual(plan["errors"], [])
        conditions = [e for e in plan["events"] if e.get("phase") == "conditioning"]
        self.assertNotIn("afterPackaging", conditions[0])
        self.assertTrue(conditions[1]["afterPackaging"])
        event = next(e for e in plan["events"] if e.get("phase") == "packaging")
        self.assertEqual(event["container"], "bottle")
        self.assertEqual(event["temperature"], q(16, "°C"))
        self.assertEqual(event["carbonation"]["temperature"], q(18, "°C"))
        self.assertEqual(event["carbonation"]["agent"]["quantity"], q(100, "g"))
        self.assertIsNone(event["durationMicros"])
        self.assertIn("packaging_requires_profile", [e["code"] for e in plan["executionBlockers"]])
        self.assertEqual(self.recipe["targets"]["carbonation"], q(5, "g/L"))
        self.recipe.pop("targets")
        self.assertEqual(validate(self.recipe), [])
        del self.pack["carbonation"]
        self.assertEqual(validate(self.recipe), [])

    def test_missing_priming_dose_stays_unknown(self):
        self.pack["carbonation"] = {"method": "priming", "agent": {"name": "Speise"}}
        self.assertEqual(validate(self.recipe), [])
        event = next(e for e in compile_plan(self.recipe)["events"] if e.get("phase") == "packaging")
        self.assertNotIn("quantity", event["carbonation"]["agent"])
        self.pack["carbonation"]["agent"]["quantity"] = q(150, "mL")
        self.assertEqual(validate(self.recipe), [])
        self.pack["carbonation"] = {"method": "priming"}
        self.assertEqual(validate(self.recipe), [])

    def test_contradictory_carbonation_details_and_duplicates_rejected(self):
        self.pack["carbonation"]["method"] = "forced"
        self.check_error("schema", f"/process/{self.pi}/carbonation")
        self.pack["carbonation"] = {"method": "none"}
        self.assertEqual(validate(self.recipe), [])
        self.pack["carbonation"] = {"method": "none", "target": q(5,"g/L")}
        self.check_error("schema", f"/process/{self.pi}/carbonation")
        self.pack["carbonation"] = {"method": "priming", "agent": {"name": "Sugar", "quantity": q(0, "g")}}
        self.assertTrue(validate(self.recipe))

    def test_packaging_is_one_checkpoint_after_fermentation(self):
        x = deepcopy(self.recipe)
        p = x["process"].pop(self.pi)
        x["process"].insert(2, p)
        self.check_error("phase_order", "/process/2/phase", x)
        x = deepcopy(self.recipe)
        x["process"].append(deepcopy(self.pack))
        self.check_error("phase_order", f"/process/{len(x['process'])-1}/phase", x)
        x = deepcopy(self.recipe)
        x["process"].append(deepcopy(x["process"][2]))
        self.check_error("phase_order", f"/process/{len(x['process'])-1}/phase", x)

    def test_packaged_conditioning_rejects_new_ingredient_additions(self):
        self.recipe["process"][-1]["otherAdditions"] = [{"name": "Flavor", "quantity": q(1, "g"), "timing": {"afterStart": q(0, "min")}}]
        self.check_error("post_packaging_additions_unsupported", f"/process/{len(self.recipe['process'])-1}/otherAdditions")
        self.recipe["process"][-1].pop("otherAdditions")
        self.pack["otherAdditions"][0]["timing"] = {"afterStart":q(1,"min")}
        self.check_error("untimed_step", f"/process/{self.pi}/otherAdditions/0/timing")

    def test_cold_hop_contact_does_not_silently_cross_package_checkpoint(self):
        ferm=self.recipe["process"][2]
        ferm["hops"]=[{"name":"Cascade", "quantity":q(2,"g"),"timing":{"beforeEnd":q(1,"d")},"contactDuration":q(8,"d")}]
        self.assertEqual(validate(self.recipe), [])
        ferm["hops"][0]["contactDuration"] = q(9, "d")
        self.check_error("contact_outside_process", "/process/2/hops/0/contactDuration")

    def test_extract_and_partial_mash_ingredients_have_correct_local_roles(self):
        x = example("extract.example")
        self.assertEqual([p["phase"] for p in x["process"]], ["boil", "fermentation", "packaging"])
        events = compile_plan(x)["events"]
        ext = next(e for e in events if e.get("group") == "fermentables")
        misc = next(e for e in events if e.get("group") == "otherAdditions")
        self.assertEqual(ext["elapsedMicros"], 0)
        self.assertEqual(misc["elapsedMicros"], ticks(q(55,"min")))
        self.assertEqual(x["process"][0]["water"], q(24,"L"))
        y = example("partial-mash.example")
        events = compile_plan(y)["events"]
        self.assertTrue(any(e.get("group")=="grist" for e in events))
        self.assertTrue(any(e.get("group")=="fermentables" and e["elapsedMicros"]==ticks(q(2,"d")) for e in events))

    def test_all_new_fields_fail_closed_on_unrepresentable_exports(self):
        for field in ("rampDuration", "endTemperature"):
            x=example("example.min")
            x["process"][0]["rests"][0][field]=q(5,"min") if field=="rampDuration" else q(60,"°C")
            for converter in (current_to_rc1,current_to_rc2,rc_to_draft):
                with self.assertRaises(ConversionError):
                    converter(x)
        x=example("example.min")
        x["process"].append({"phase":"packaging"})
        for converter in (current_to_rc1,current_to_rc2,rc_to_draft):
            with self.assertRaises(ConversionError):
                converter(x)
        x=example("example.min")
        x["process"][0]["rests"][0]["transition"]={"method":"directHeat"}
        for converter in (current_to_rc1,current_to_rc2,rc_to_draft):
            with self.assertRaises(ConversionError):
                converter(x)


if __name__ == "__main__":
    unittest.main()
