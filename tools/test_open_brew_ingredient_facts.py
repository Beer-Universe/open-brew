"""Compatibility and validation of optional recipe-local ingredient facts."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest

from jsonschema import Draft202012Validator
from validate_open_brew import SCHEMA, read_json, validate, compile_plan, dump_json, MAX_INTEGER
from hybrid_conversion import current_to_rc1, current_to_rc2, rc_to_draft, flat_to_current, rc1_to_current, ConversionError

ROOT=Path(__file__).resolve().parents[1]
def example(name):
    return read_json(ROOT/"v1.0.0"/("open-brew-1-0-0."+name+".json"))
def q(value,unit):
    return {"value":value,"unit":unit}
def ref(id="0007"):
    return {"system":"org.example.products","id":id}
def y(value,basis):
    return {"value":value,"unit":"%","basis":basis}

class IngredientFactTests(unittest.TestCase):
    def setUp(self):
        self.schema=read_json(SCHEMA)
        self.min=example("example.min")
    def invalid(self,x,code=None):
        errors=validate(x,self.schema)
        self.assertTrue(errors,x)
        if code is not None:
            self.assertIn(code,[e["code"] for e in errors],errors)
        return errors
    def test_examples_and_old_minimum(self):
        Draft202012Validator.check_schema(self.schema)
        self.assertEqual(validate(self.min,self.schema),[])
        for name in ("example","staged-fermentation","kettle-sour.example","decoction-single.example",
                     "decoction-double.example","decoction-mash-out.example","ingredient-facts.example"):
            self.assertEqual(validate(example(name),self.schema),[],name)
        minimal=example("example.min")
        for group in ("grist","hops","cultures"):
            a=next(p[group][0] for p in minimal["process"] if group in p)
            for f in ("productRef","manufacturer","form","material","extractYield","diastaticPower","strainRef","viableCellCount","pitchTemperature"):
                self.assertNotIn(f,a)
    def test_ingredient_facts_compile_without_reinterpretation(self):
        recipe=example("ingredient-facts.example")
        original=deepcopy(recipe)
        plan=compile_plan(recipe,self.schema)
        self.assertEqual(plan["errors"],[])
        self.assertEqual(plan["executionBlockers"],[])
        additions=[e for e in plan["events"] if e["kind"]=="addition"]
        self.assertEqual(additions[0]["diastaticPower"],q(250,"WK"))
        self.assertEqual(additions[1]["diastaticPower"],q(0,"Lintner"))
        self.assertEqual(additions[0]["extractYield"],y(80,"fine_grind_dry"))
        first=next(e for e in additions if e["name"]=="Whole cone hops")
        self.assertEqual(first["path"],"/process/1/firstWortHops/0")
        self.assertEqual(first["form"],"whole_cone")
        yeast=next(e for e in additions if e["group"]=="cultures")
        self.assertEqual(yeast["productRef"]["id"],"0007")
        self.assertEqual(yeast["strainRef"]["id"],"S-123")
        self.assertEqual(yeast["quantity"],q(11.5,"g"))
        self.assertEqual(yeast["viableCellCount"],q(100000000000,"cells"))
        self.assertEqual(yeast["pitchTemperature"],q(18,"°C"))
        self.assertEqual(recipe,original)
        self.assertEqual(read_json(SimpleNamespace(read_text=lambda **kwargs:dump_json(recipe))),original)
    def test_manufacturer_and_product_reference_independent(self):
        for group,idx in (("grist",0),("hops",1),("cultures",2)):
            for field,value in (("manufacturer","Example maker"),("productRef",ref())):
                with self.subTest(group=group,field=field):
                    x=deepcopy(self.min)
                    x["process"][idx][group][0][field]=value
                    self.assertEqual(validate(x,self.schema),[])
            for bad in ({},{"system":"org.example"},{"id":"42"},{"system":"Example","id":"42"},
                        {"system":"org.example","id":42},{"system":"org.example","id":" "},
                        {"system":"org.example","id":" 42"},{"system":"org.example","id":"42 "},
                        {"system":"org.example","id":"42\n"},{"system":"org.example\n","id":"42"},
                        {"system":"org.example","id":"4\t2"},{"system":"org.example","id":"42","extra":"x"}):
                with self.subTest(group=group,bad=bad):
                    x=deepcopy(self.min);x["process"][idx][group][0]["productRef"]=bad
                    self.invalid(x,"schema")
    def test_references_are_typed_and_opaque(self):
        x=deepcopy(self.min)
        yeast=x["process"][-1]["cultures"][0]
        yeast.update({"manufacturer":"Example Lab","productRef":ref("0007"),
                      "strainRef":{"system":"org.example.strains","id":"X 07"}})
        self.assertEqual(validate(x,self.schema),[])
        yeast["productId"]="0007";self.invalid(x,"schema");del yeast["productId"]
        yeast["strainRef"]={"id":"X 07"};self.invalid(x,"schema")
        x=deepcopy(self.min);x["process"][1]["hops"][0]["strainRef"]=ref()
        self.invalid(x,"schema")
    def test_material_categories_and_yield_basis(self):
        for material in ("malt","grain","adjunct","extract","sugar"):
            for basis in ("as_supplied","dry_matter","fine_grind_dry"):
                with self.subTest(material=material,basis=basis):
                    x=deepcopy(self.min);a=x["process"][0]["grist"][0]
                    a.update({"material":material,"extractYield":y(75,basis)})
                    if basis=="fine_grind_dry" and material in ("adjunct","extract","sugar"):
                        self.invalid(x,"schema")
                    else:
                        self.assertEqual(validate(x,self.schema),[])
        x=deepcopy(self.min);a=x["process"][0]["grist"][0]
        a["extractYield"]=y(0,"fine_grind_dry")
        self.assertEqual(validate(x,self.schema),[]) # type intentionally unknown
        a["material"]="beer";self.invalid(x,"schema");del a["material"]
        for bad in ({"value":75,"unit":"%"},y(75,"unknown"),y(-1,"as_supplied"),y(100.01,"dry_matter"),
                    {"value":75,"unit":"g","basis":"as_supplied"},y(True,"dry_matter")):
            with self.subTest(bad=bad):
                a["extractYield"]=bad;self.invalid(x,"schema")
    def test_diastatic_power_zero_unknown_and_material(self):
        x=deepcopy(self.min);a=x["process"][0]["grist"][0]
        for unit in ("WK","Lintner"):
            for value in (0,25.25,300):
                a["diastaticPower"]=q(value,unit)
                self.assertEqual(validate(x,self.schema),[])
        for material in ("malt","grain"):
            a["material"]=material;self.assertEqual(validate(x,self.schema),[])
        for material in ("adjunct","sugar","extract"):
            a["material"]=material;self.invalid(x,"schema")
        del a["material"]
        for bad in (q(-1,"WK"),q(True,"Lintner"),q(5,"°WK"),q(40,"%"),q(MAX_INTEGER+1,"WK")):
            a["diastaticPower"]=bad;self.invalid(x)
        del a["diastaticPower"];self.assertEqual(validate(x,self.schema),[])
    def test_hop_forms_all_local_positions(self):
        for form in ("pellet","whole_cone","plug","extract"):
            x=example("ingredient-facts.example")
            x["process"][1]["firstWortHops"][0]["form"]=form
            x["process"][2]["hops"][0]["form"]=form
            x["process"][3]["hops"][0]["form"]=form
            self.assertEqual(validate(x,self.schema),[])
        x=deepcopy(self.min);x["process"][1]["hops"][0]["form"]="leaf";self.invalid(x,"schema")
    def test_culture_form_and_count_not_physical_dose(self):
        x=deepcopy(self.min);a=x["process"][-1]["cultures"][0]
        for form in ("dry","liquid"):
            for amount in (q(11.5,"g"),q(150,"mL")):
                a.update({"form":form,"quantity":amount,"viableCellCount":q(100000000000,"cells")})
                self.assertEqual(validate(x,self.schema),[]) # no assumption form implies mass/volume
        for bad in (q(0,"cells"),q(-1,"cells"),q(1.5,"cells"),q(True,"cells"),
                    q(MAX_INTEGER+1,"cells"),q(100,"mL"),q(100,"cells/mL")):
            a["viableCellCount"]=bad;self.invalid(x)
        a["viableCellCount"]=q(100000000000,"cells")
        a["form"]="slant";self.invalid(x,"schema");del a["form"]
        del a["quantity"];self.invalid(x,"schema") # cell count supplements, never replaces dose
        a["quantity"]=q(100000000000,"cells");self.invalid(x,"schema")
    def test_pitch_temperature_independent_and_optional(self):
        x=deepcopy(self.min)
        phase=x["process"][-1]
        a=phase["cultures"][0]
        self.assertNotIn("pitchTemperature",a)
        a["pitchTemperature"]=q(12.5,"°C")
        phase["cultures"].append({"name":"Second culture","quantity":q(1,"g"),"pitchTemperature":q(17,"°C")})
        self.assertEqual(validate(x,self.schema),[])
        events=[e for e in compile_plan(x,self.schema)["events"] if e.get("group")=="cultures"]
        self.assertEqual([e["pitchTemperature"] for e in events],[q(12.5,"°C"),q(17,"°C")])
        self.assertNotEqual(a["pitchTemperature"],phase["temperature"])
        for bad in (q(12,"°F"),q(True,"°C"),q(-31,"°C"),q(131,"°C"),None,{"value":12}):
            a["pitchTemperature"]=bad
            self.invalid(x,"schema")
        a.pop("pitchTemperature")
        self.assertEqual(validate(x,self.schema),[])
        x["process"][1]["hops"][0]["pitchTemperature"]=q(12,"°C")
        self.invalid(x,"schema")
    def test_all_typed_variants_and_scope(self):
        x=example("ingredient-facts.example")
        # Timed fermentable in boil, no-time grist, hops and other additions at local start.
        x["process"][0]["otherAdditions"]=[{"name":"Example enzyme","quantity":q(1,"g"),"manufacturer":"Maker","productRef":ref("E")}]
        x["process"][0]["hops"]=[{"name":"Mash hops","quantity":q(1,"g"),"form":"pellet","productRef":ref("H")}]
        self.assertEqual(validate(x,self.schema),[])
        x["process"][0]["otherAdditions"][0]["diastaticPower"]=q(10,"WK")
        self.invalid(x,"schema")
        sour=example("kettle-sour.example")
        culture=next(p["cultures"][0] for p in sour["process"] if p["phase"]=="souring")
        culture.update({"form":"liquid","productRef":ref("LAB"),"viableCellCount":q(1000000,"cells")})
        self.assertEqual(validate(sour,self.schema),[])
    def test_old_formats_do_not_get_invented_ingredient_facts(self):
        flat=read_json(ROOT/"tools"/"fixtures"/"flat-min.json")
        current=flat_to_current(flat)
        self.assertEqual(validate(current,self.schema),[])
        for ev in compile_plan(current,self.schema)["events"]:
            self.assertFalse(any(f in ev for f in ("manufacturer","productRef","diastaticPower","extractYield","viableCellCount","form","pitchTemperature")))
        self.assertEqual(rc_to_draft(current),flat)
        self.assertEqual(rc1_to_current(current_to_rc1(current)),current)
    def test_downcast_each_new_field_blocks(self):
        changes=[
            (0,"grist","manufacturer","Example"),(0,"grist","productRef",ref()),
            (0,"grist","material","malt"),(0,"grist","extractYield",y(80,"fine_grind_dry")),
            (0,"grist","diastaticPower",q(0,"WK")),(1,"hops","form","pellet"),
            (2,"cultures","strainRef",ref("S")), (2,"cultures","form","dry"),
            (2,"cultures","viableCellCount",q(100,"cells")), (2,"cultures","pitchTemperature",q(12,"°C")),
        ]
        for idx,group,field,value in changes:
            with self.subTest(group=group,field=field):
                x=deepcopy(self.min);x["process"][idx][group][0][field]=value
                self.assertEqual(validate(x,self.schema),[])
                for adapter in (current_to_rc1,current_to_rc2,rc_to_draft):
                    with self.assertRaises(ConversionError) as err:
                        adapter(x)
                    if adapter is rc_to_draft:
                        self.assertEqual(err.exception.issues[0]["path"],f"/process/{idx}/{group}/0/{field}")
                        self.assertEqual(err.exception.issues[0]["code"],"unsupported_hybrid_field")
    def test_first_wort_downcast_points_to_original_field(self):
        x=deepcopy(self.min)
        x["process"].insert(1,{"phase":"lauter","firstWort":{"otherAdditions":[{"name":"Other","quantity":q(1,"g"),"manufacturer":"Example"}]}})
        self.assertEqual(validate(x,self.schema),[])
        with self.assertRaises(ConversionError) as err:
            rc_to_draft(x)
        self.assertEqual(err.exception.issues[0]["path"],"/process/1/firstWort/otherAdditions/0/manufacturer")

if __name__=="__main__":
    unittest.main()
