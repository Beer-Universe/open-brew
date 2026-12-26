from copy import deepcopy
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
import unittest
from jsonschema import Draft202012Validator
from validate_open_brew import SCHEMA,read_json,validate,compile_plan,ticks,MAX_INTEGER,dump_json
from hybrid_conversion import flat_to_current,rc_to_draft,ConversionError,FLAT_SCHEMA

ROOT=Path(__file__).resolve().parents[1]
EXAMPLES=ROOT/"v1.0.0"
PREFIX="open-brew-1-0-0."
def example(suffix):return read_json(EXAMPLES/(PREFIX+suffix+".json"))
def flat(name):return read_json(Path(__file__).resolve().parent/"fixtures"/("flat-"+name+".json"))
def q(value,unit):return {"value":value,"unit":unit}
def norm(value):
    if isinstance(value,dict):return {k:norm(v) for k,v in value.items() if not (k=="additions" and v==[])}
    if isinstance(value,list):return [norm(v) for v in value]
    return value

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.schema=read_json(SCHEMA)
        self.flat_schema=read_json(FLAT_SCHEMA)
        self.recipe=example("example.min")
    def check(self,code,recipe=None,path=None):
        errors=validate(self.recipe if recipe is None else recipe,self.schema)
        self.assertIn(code,[e["code"] for e in errors],errors)
        if path is not None:self.assertIn(path,[e["path"] for e in errors if e["code"]==code])
    def test_examples(self):
        Draft202012Validator.check_schema(self.schema)
        for name in ("example.min","example","staged-fermentation","kettle-sour.example"):
            self.assertEqual(validate(example(name),self.schema),[],name)
    def test_roundtrip_previous_examples(self):
        for suffix in ("min","full","staged"):
            source=flat(suffix)
            hybrid=flat_to_current(source,self.flat_schema,self.schema)
            self.assertEqual(validate(hybrid,self.schema),[])
            self.assertEqual(norm(rc_to_draft(hybrid,self.flat_schema,self.schema)),norm(source))
    def test_mixed_group_order_and_explicit_zero_unit(self):
        x=flat("min");h=x["steps"][2]["additions"][0]
        other={"kind":"other","name":"Flavouring","quantity":q(1,"g"),"timing":{"anchor":"step_start","offset":q(0,"h")}}
        x["steps"][2]["additions"]=[other,h,deepcopy(other)]
        rc=flat_to_current(x,self.flat_schema,self.schema)
        self.assertEqual(rc["process"][1]["hops"][0]["order"],1)
        self.assertEqual([a["order"] for a in rc["process"][1]["otherAdditions"]],[0,2])
        self.assertEqual(norm(rc_to_draft(rc,self.flat_schema,self.schema)),norm(x))
    def test_first_wort_cross_group_order(self):
        x=flat("full")
        first=next(s for s in x["steps"] if s["kind"]=="first_wort")
        first["additions"].append({"kind":"other","name":"Misc","quantity":q(1,"g"),"timing":{"anchor":"step_start","offset":q(0,"min")}})
        rc=flat_to_current(x,self.flat_schema,self.schema)
        compiled=compile_plan(rc,self.schema)
        first_events=[e for e in compiled["events"] if e["kind"]=="addition" and ("firstWort" in e["path"])]
        self.assertEqual([e["group"] for e in first_events],["hops","otherAdditions"])
        self.assertEqual(norm(rc_to_draft(rc,self.flat_schema,self.schema)),norm(x))
    def test_empty_additions_and_explicit_empty_first_wort(self):
        x=flat("full")
        first=next(s for s in x["steps"] if s["kind"]=="first_wort")
        first["additions"]=[]
        rc=flat_to_current(x,self.flat_schema,self.schema)
        lauter=next(p for p in rc["process"] if p["phase"]=="lauter")
        self.assertEqual(lauter["firstWort"],{})
        self.assertEqual(norm(rc_to_draft(rc,self.flat_schema,self.schema)),norm(x))
    def test_exact_time_and_overflow(self):
        boil=self.recipe["process"][1]
        boil["duration"]=q(1.13,"h")
        boil["hops"][0]["timing"]={"beforeEnd":q(67.8,"min")}
        self.assertEqual(ticks(q(1.13,"h")),ticks(q(67.8,"min")))
        self.assertEqual(validate(self.recipe,self.schema),[])
        boil["hops"][0]["timing"]["beforeEnd"]=q(4068.000001,"s")
        self.check("addition_outside_step",path="/process/1/hops/0/timing")
    def test_time_precision(self):
        with self.assertRaises(ValueError):ticks(q(0.0000001,"s"))
        with self.assertRaises(ValueError):ticks(q(MAX_INTEGER,"d"))
        self.recipe["process"][1]["hops"][0]["timing"]["beforeEnd"]=q(0.0000001,"s")
        self.check("time_precision",path="/process/1/hops/0/timing/beforeEnd")
    def test_both_anchors_and_missing_hop_time(self):
        a=self.recipe["process"][1]["hops"][0]
        a["timing"]["afterStart"]=q(0,"min");self.check("schema")
        a.pop("timing");self.check("schema")
    def test_alpha_acid_only_hops(self):
        self.recipe["process"][0]["grist"][0]["alphaAcid"]=q(12,"%")
        self.check("schema")
    def test_wrong_dimension(self):
        self.recipe["process"][1]["hops"][0]["quantity"]=q(3,"L")
        self.check("schema")
    def test_missing_culture_and_hot_culture(self):
        del self.recipe["process"][-1]["cultures"]
        self.check("missing_fermentation_culture")
        self.recipe["process"][0]["cultures"]=[{"name":"Yeast","quantity":q(4,"g")}]
        self.check("schema")
    def test_missing_hot_real_checkpoint(self):
        self.recipe["process"]=[self.recipe["process"][-1]]
        self.recipe["process"][0]["fermentables"]=[{"name":"Sugar","quantity":q(4,"kg"),"timing":{"afterStart":q(0,"min")}}]
        self.check("missing_hot_process")
    def test_no_boil_raw_requires_real_hot_and_no_phantom_contact(self):
        del self.recipe["process"][1]
        self.assertEqual(validate(self.recipe,self.schema),[])
        self.recipe["postBoilHopContact"]={"duration":q(0,"min")}
        self.check("post_boil_without_boil")
    def test_extract_fresh_water(self):
        self.recipe["process"][0]={"phase":"heat","water":q(24,"L"),"temperature":q(75,"°C"),"duration":q(10,"min"),
            "fermentables":[{"name":"Extract","quantity":q(3,"kg"),"timing":{"afterStart":q(0,"min")}}]}
        self.recipe["process"][1]["water"]=q(1,"L")
        self.assertEqual(validate(self.recipe,self.schema),[])
        with self.assertRaisesRegex(ConversionError,"unsupported_hybrid_phase"):rc_to_draft(self.recipe,self.flat_schema,self.schema)
    def test_gravity_and_safe_revision(self):
        self.recipe["targets"]={"originalGravity":q(1.1,"SG"),"originalExtract":q(12,"°P")}
        self.check("duplicate_gravity_target")
        self.recipe.pop("targets");self.recipe["revision"]=MAX_INTEGER+1
        self.check("invalid_number",path="/revision")
    def test_unknown_and_zero(self):
        self.recipe["postBoilHopContact"]={"duration":q(0,"min")}
        self.assertEqual(validate(self.recipe,self.schema),[])
        rc=flat_to_current(rc_to_draft(self.recipe,self.flat_schema,self.schema),self.flat_schema,self.schema)
        self.assertEqual(rc["postBoilHopContact"]["duration"],q(0,"min"))
    def test_conditioning_hot_return_and_repeated_cold(self):
        self.recipe["process"].append(deepcopy(self.recipe["process"][-1]))
        self.assertEqual(validate(self.recipe,self.schema),[])
        self.recipe["process"].append(deepcopy(self.recipe["process"][1]))
        self.check("phase_order")
    def test_multiple_orphan_mash_and_bad_lauter(self):
        self.recipe["process"].insert(1,deepcopy(self.recipe["process"][0]))
        self.check("phase_order",path="/process/1/phase")
        self.recipe=example("example.min");self.recipe["process"].insert(2,{"phase":"lauter","sparge":{"water":q(2,"L")}})
        self.check("phase_order",path="/process/2/phase")
    def test_event_sour_and_static_blocker(self):
        x=example("kettle-sour.example")
        plan=compile_plan(x,self.schema)
        self.assertEqual(plan["errors"],[])
        self.assertEqual([e["code"] for e in plan["executionBlockers"]],["event_bound_phase"])
        x["process"].pop(-2);self.check("phase_order",x)
    def test_event_fermentation_before_end_unknown(self):
        f=self.recipe["process"][-1];del f["duration"]
        f["endCondition"]={"metric":"specificGravity","operator":"atMost","value":1.012};f["maximumDuration"]=q(5,"d")
        f["hops"]=[{"name":"Dry hop","quantity":q(1,"g"),"timing":{"beforeEnd":q(1,"d")}}]
        plan=compile_plan(self.recipe,self.schema)
        self.assertEqual(plan["errors"],[])
        self.assertIsNone(plan["events"][-1]["elapsedMicros"])
        f["hops"][0]["timing"]["beforeEnd"]=q(6,"d")
        self.check("addition_outside_step")
    def test_cold_contact_crosses_stages(self):
        x=example("staged-fermentation")
        plan=compile_plan(x,self.schema)
        dry=next(e for e in plan["events"] if "contactDurationMicros" in e)
        self.assertEqual(dry["contactDurationMicros"],ticks(q(3,"d")))
        f=next(p for p in x["process"] if p.get("id")=="main");f["hops"][0]["contactDuration"]=q(365,"d")
        self.check("contact_outside_process",x)
    def test_duplicate_phase_id(self):
        self.recipe["process"][1]["id"]=self.recipe["process"][2]["id"]="same"
        self.check("duplicate_phase_id")
    def test_incomplete_addition_order(self):
        self.recipe["process"][1]["hops"][0]["order"]=1
        self.check("invalid_addition_order")
    def test_untimed_anchors_and_mash_temp_decrease(self):
        mash=self.recipe["process"][0]
        mash["rests"].append({"temperature":q(62,"°C"),"duration":q(20,"min")})
        self.assertEqual(validate(self.recipe,self.schema),[])
        mash["grist"][0]["timing"]={"beforeEnd":q(0,"min")}
        self.check("untimed_step")
    def test_extensions_roundtrip_and_required_blocker(self):
        x=flat("min");x["extensions"]={"example.data":{"other":"value","mustUnderstand":True}}
        rc=flat_to_current(x,self.flat_schema,self.schema)
        self.assertEqual(rc["extensions"],x["extensions"])
        self.assertEqual(norm(rc_to_draft(rc,self.flat_schema,self.schema)),norm(x))
        self.assertEqual(compile_plan(rc,self.schema)["executionBlockers"][0]["code"],"unknown_required_extension")
    def test_hybrid_only_fields_fail_inverse(self):
        for field in ("style","source"):
            x=example("example.min");x["info"][field]={"name":"Test"} if field=="style" else "Source"
            with self.assertRaisesRegex(ConversionError,"unsupported_hybrid_field"):rc_to_draft(x,self.flat_schema,self.schema)
        x=example("example.min");x["process"][1]["water"]=q(1,"L")
        with self.assertRaisesRegex(ConversionError,"unsupported_hybrid_field"):rc_to_draft(x,self.flat_schema,self.schema)
    def test_old_ambiguous_format_and_hot_culture_fail_closed(self):
        with self.assertRaisesRegex(ConversionError,"unsupported_source_format"):flat_to_current({"openBrewVersion":"1.0.0","brew":{}},self.flat_schema,self.schema)
        x=flat("min");x["steps"][0]["additions"].append(x["steps"][-1]["additions"][0])
        with self.assertRaisesRegex(ConversionError,"unsupported_culture_placement"):flat_to_current(x,self.flat_schema,self.schema)
        x=flat("min");x["steps"][0]["additions"][0]["alphaAcid"]=q(12,"%")
        with self.assertRaisesRegex(ConversionError,"unsupported_ingredient_field"):flat_to_current(x,self.flat_schema,self.schema)
    def test_parser(self):
        def read(text):return read_json(SimpleNamespace(read_text=lambda **kwargs:text))
        for bad in ('{"x":1,"x":2}','{"x":NaN}','{"x":1e309}','{"x":1e-999}','{"x":1.00000000000000001}'):
            with self.assertRaises(ValueError,msg=bad):read(bad)
        self.assertEqual(read('{"x":1.13}'),{"x":1.13})
    def test_lossless_opaque_extension_numbers(self):
        def read(text):return read_json(SimpleNamespace(read_text=lambda **kwargs:text))
        extension='{"extensions":{"example.exact":{"huge":9007199254740993901,"exponent":1e999,"precision":0.12345678901234567890123456789}}}'
        parsed=read(extension)["extensions"]
        x=example("example.min");x["extensions"]=parsed
        self.assertEqual(validate(x,self.schema),[])
        restored=flat_to_current(rc_to_draft(x,self.flat_schema,self.schema),self.flat_schema,self.schema)
        self.assertEqual(restored["extensions"],parsed)
        serialized=dump_json(restored)
        self.assertIn("9007199254740993901",serialized)
        self.assertIn("0.12345678901234567890123456789",serialized)
        self.assertEqual(read(serialized)["extensions"]["example.exact"]["exponent"],Decimal("1e999"))
        x["extensions"]["example.exact"]["invalid"]=float("inf")
        self.check("invalid_number",x)
    def test_timestamp_and_localized_names(self):
        self.recipe["info"]["createdAt"]="2026-12-26T14:00:00"
        self.check("schema")
        self.recipe["info"]["createdAt"]="2026-12-26T14:00:00+01:00"
        self.assertEqual(validate(self.recipe,self.schema),[])
        self.recipe["info"]["name"]={"de":" "}
        self.check("schema")
    def test_compiler_orders_local_events_by_elapsed_time(self):
        hops=self.recipe["process"][1]["hops"]
        hops.insert(0,{"name":"Later","quantity":q(2,"g"),"timing":{"beforeEnd":q(0,"min")}})
        hops.append({"name":"Earlier","quantity":q(2,"g"),"timing":{"afterStart":q(1,"min")}})
        e=[e for e in compile_plan(self.recipe,self.schema)["events"] if e.get("group")=="hops"]
        self.assertEqual([x["name"] for x in e],["Earlier","Cascade","Later"])

if __name__=="__main__":
    unittest.main()
