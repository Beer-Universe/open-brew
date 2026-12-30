"""Reference validation of the released Open Brew 1.0.0 format (no network or writes)."""
import argparse
from datetime import datetime
from decimal import Decimal
from fractions import Fraction
import json
from math import isfinite
from pathlib import Path
import re
from jsonschema import Draft202012Validator, FormatChecker

ROOT=Path(__file__).resolve().parents[1]
SCHEMA=ROOT/"v1.0.0/open-brew-1-0-0.schema.json"
VERSION="1.0.0"
RC1_VERSION="1.0.0-rc.1"
RC2_VERSION="1.0.0-rc.2"
HISTORICAL=ROOT/"tools/fixtures/historical"
RC1_SCHEMA=HISTORICAL/"rc1.schema.json"
RC2_SCHEMA=HISTORICAL/"rc2.schema.json"
TIME_FACTORS={"s":1000000,"min":60000000,"h":3600000000,"d":86400000000}
MAX_INTEGER=9007199254740991
FORMATS=FormatChecker()

@FORMATS.checks("date-time", raises=ValueError)
def supported_timestamp(value):
    if not isinstance(value,str):
        return True
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",value):
        return False
    return datetime.fromisoformat(value.replace("Z","+00:00")).tzinfo is not None

def read_json(path):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key]=value
        return result
    def reject_constant(value):
        raise ValueError(f"non-JSON number: {value}")
    # Parse all decimals exactly before deciding if a field is interpreted.
    # Opaque namespaced extension values need not fit the core's binary64 profile.
    parsed=json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs,parse_constant=reject_constant,parse_float=Decimal)
    def normalize(value,path=(),opaque=False):
        if isinstance(value,dict):
            return {k:normalize(x,(*path,k),opaque or (not path and k=="extensions")) for k,x in value.items()}
        if isinstance(value,list):
            return [normalize(x,(*path,i),opaque) for i,x in enumerate(value)]
        if isinstance(value,Decimal) and not opaque:
            result=float(value)
            if not isfinite(result) or Decimal(str(result))!=value:
                raise ValueError("number outside interoperable decimal range")
            return result
        return value
    return normalize(parsed)

def dump_json(value,*,sort_keys=False,ensure_ascii=False):
    """JSON serialization with arbitrary opaque Decimal values as number tokens.

    Exact numeric values are preserved. For byte-exact original spelling retain
    the raw original file; the object-based translator does not promise spacing,
    exponent case or key-order identity.
    """
    if isinstance(value,Decimal):
        if not value.is_finite():raise ValueError("non-JSON number")
        return str(value)
    if isinstance(value,dict):
        keys=sorted(value) if sort_keys else value
        return "{"+",".join(json.dumps(k,ensure_ascii=ensure_ascii)+":"+dump_json(value[k],sort_keys=sort_keys,ensure_ascii=ensure_ascii) for k in keys)+"}"
    if isinstance(value,(list,tuple)):
        return "["+",".join(dump_json(x,sort_keys=sort_keys,ensure_ascii=ensure_ascii) for x in value)+"]"
    return json.dumps(value,ensure_ascii=ensure_ascii,allow_nan=False,separators=(",",":"))

def pointer(path):
    return "".join("/"+str(p).replace("~","~0").replace("/","~1") for p in path)

def issue(code,path,detail):
    return {"code":code,"path":pointer(path),"message":detail}

def ticks(q):
    """Integer microseconds in interoperable safe-integer range or ValueError."""
    count=Fraction(str(q["value"]))*TIME_FACTORS[q["unit"]]
    if count.denominator!=1 or not 0<=count<=MAX_INTEGER:
        raise ValueError("Time is not representable as a safe integer number of microseconds.")
    return int(count)

def _schema_errors(schema,recipe):
    validator=Draft202012Validator(schema,format_checker=FORMATS)
    def refine(v):
        if v.validator=="oneOf" and isinstance(v.instance,dict):
            key=next((k for k in ("phase","method") if k in v.instance),None)
            discriminator=v.instance.get(key)
            idx=next((i for i,b in enumerate(v.validator_value) if b.get("properties",{}).get(key,{}).get("const")==discriminator and discriminator is not None),None)
            if idx is not None:
                refined=[e for e in v.context if e.schema_path and e.schema_path[0]==idx]
                if refined:
                    return [r for e in refined for r in refine(e)]
        if list(v.absolute_path)==["targets"] and v.validator=="not":
            return [issue("duplicate_gravity_target",v.absolute_path,"Specify originalGravity or originalExtract, not both.")]
        return [issue("schema",v.absolute_path,v.message)]
    return sorted([result for e in validator.iter_errors(recipe) for result in refine(e)],key=lambda e:(e["path"],e["code"],e["message"]))

def _bounded_numbers(value,path=(),opaque=False):
    # Core operands must be interoperable. Extension numbers are not operands
    # until an independently validated extension implementation interprets them.
    if isinstance(value,dict):
        for k,x in value.items():
            yield from _bounded_numbers(x,(*path,k),opaque or (not path and k=="extensions"))
    elif isinstance(value,list):
        for i,x in enumerate(value):
            yield from _bounded_numbers(x,(*path,i),opaque)
    elif type(value) in (float,int) or isinstance(value,Decimal):
        try:
            if opaque:
                if isinstance(value,float) and not isfinite(value):raise ValueError()
                if isinstance(value,Decimal) and not value.is_finite():raise ValueError()
            elif not isfinite(value) or abs(value)>MAX_INTEGER or isinstance(value,Decimal) and Decimal(str(float(value)))!=value:
                raise ValueError()
        except (OverflowError,ValueError):
            yield issue("invalid_number",path,"Number is not valid JSON or exceeds the interpreted core number range.")

GROUPS=("grist","fermentables","cultures","hops","otherAdditions")

# These recipe-local ingredient facts do not alter timing or the physical dose.
# They are emitted unchanged for downstream identity resolution and calculations.
INGREDIENT_FACTS=("manufacturer","productRef","material","extractYield","diastaticPower",
                  "form","strainRef","viableCellCount","pitchTemperature")


def has_possible_mash_material(additions):
    """Unknown/legacy and non-extract/sugar additions conservatively retain mash presence."""
    return any(a.get("material") not in ("sugar","extract") for a in additions)

def mash_transitions(phase,path):
    """Yield rest/mash-out targets and exact paths to their declared transitions."""
    if phase.get("phase")!="mash":return
    for j,rest in enumerate(phase.get("rests",[])):
        if "transition" in rest:
            yield rest,(*path,"rests",j,"transition")
    if "transition" in phase.get("mashOut",{}):
        yield phase["mashOut"],(*path,"mashOut","transition")

def _validate(recipe,schema,compile_events=False):
    if isinstance(recipe,dict) and recipe.get("openBrewVersion")==VERSION:
        canonical_shape="process" in recipe or "info" in recipe
        if canonical_shape and "steps" in recipe:
            return [issue("ambiguous_format",[],"Mixed grouped and flat recipe shapes; explicit review required.")],[]
        if not canonical_shape:
            return [issue("legacy_draft",[],"Earlier incompatible 1.0.0 draft or unidentifiable document; explicit pinned import required.")],[]
    n=list(_bounded_numbers(recipe))
    if n:return n,[]
    errs=_schema_errors(schema,recipe)
    if errs:return errs,[]
    errors=[];events=[]
    seen=set();has_mash=False;hot=False;fermentable=False;fermentation=False;pitched=False;cold=False;boils=[]
    pending_contacts=[];packaging_index=None
    def add(code,p,msg):errors.append(issue(code,p,msg))
    def time(q,p):
        try:return ticks(q)
        except (ValueError,TypeError,OverflowError,KeyError):
            add("time_precision",p,"Time must be a non-negative, safe integral number of microseconds.")
            return None
    def duration(s,p):
        return time(s["duration"],(*p,"duration")) if "duration" in s else None
    def mash_transition(target,p,has_mash_material):
        if "transition" not in target:return
        t=target["transition"];tp=(*p,"transition");method=t["method"]
        event={"kind":"mashTransition","path":pointer(tp),"method":method,"targetTemperature":target["temperature"]}
        if method=="decoction":
            if not has_mash_material:
                add("decoction_without_mash_material",(*tp,"portion"),"A decoction must draw from already mashed material, not fresh water or only explicitly classified extract/sugar.")
            event["portion"]=t["portion"]
            if "consistency" in t:event["consistency"]=t["consistency"]
            event["portionRests"]=[
                {"temperature":rest["temperature"],"durationMicros":duration(rest,(*tp,"rests",j))}
                for j,rest in enumerate(t.get("rests",[]))]
            event["boilDurationMicros"]=time(t["boilDuration"],(*tp,"boilDuration"))
        elif method=="infusion":
            event["water"]=t["water"]
            if "waterTemperature" in t:event["waterTemperature"]=t["waterTemperature"]
        if compile_events:events.append(event)
    def mash_hold(target,p,kind):
        event={"kind":kind,"path":pointer(p),"temperature":target["temperature"],"durationMicros":duration(target,p)}
        if "rampDuration" in target:
            event["rampDurationMicros"]=time(target["rampDuration"],(*p,"rampDuration"))
        if "endTemperature" in target:event["endTemperature"]=target["endTemperature"]
        if compile_events:events.append(event)
        return event["durationMicros"]
    def collect(s,p,span,kind,untimed=False,first_wort=False):
        nonlocal fermentable,pitched
        rows=[]
        for group in GROUPS:
            field="firstWortHops" if first_wort and group=="hops" else group
            for j,a in enumerate(s.get(field,[])):
                rows.append((a,(*p,field,j),group))
        ordered=[a.get("order") for a,_,_ in rows]
        if any(o is not None for o in ordered):
            if any(o is None for o in ordered) or sorted(ordered)!=list(range(len(rows))):
                add("invalid_addition_order",p,"When supplied, order must cover all additions in this step exactly once, zero-based.")
            else:rows.sort(key=lambda e:e[0]["order"])
        if len(rows)>100:
            add("too_many_additions",p,"At most 100 additions per local step.")
        emitted=[]
        for a,path,group in rows:
            if group in ("grist","fermentables"):fermentable=True
            if group=="cultures" and kind=="fermentation":pitched=True
            timing=a.get("timing",{"afterStart":{"value":0,"unit":"min"}})
            anchor,=timing
            offset=time(timing[anchor],(*path,"timing",anchor))
            if offset is None:continue
            if untimed and (anchor!="afterStart" or offset!=0):
                add("untimed_step",(*path,"timing"),"Untimed steps only allow afterStart + zero.")
                continue
            if span is not None and offset>span:
                add("addition_outside_step",(*path,"timing"),"Addition offset exceeds step duration.")
                continue
            elapsed=span-offset if anchor=="beforeEnd" and span is not None else offset if anchor=="afterStart" else None
            residence=None
            if "contactDuration" in a:
                residence=time(a["contactDuration"],(*path,"contactDuration"))
                if residence is not None:
                    pending_contacts.append((p[1],elapsed,residence,path))
            if compile_events:
                event={"kind":"addition","path":pointer(path),"group":group,"name":a["name"],
                    "quantity":a["quantity"],"anchor":anchor,"offsetMicros":offset,"elapsedMicros":elapsed}
                event.update({field:a[field] for field in INGREDIENT_FACTS if field in a})
                if residence is not None:event["contactDurationMicros"]=residence
                emitted.append(event)
        # Exact within-step time; equal times retain explicit or canonical group/index order.
        events.extend(sorted(emitted,key=lambda e:(e["elapsedMicros"] is None,e["elapsedMicros"] or 0)))
    def first_wort_collect(phase,p):
        fw=phase.get("firstWort",{})
        # Retain exact diagnostic paths while combining simultaneous first-wort additions.
        virtual={k:fw[k] for k in ("fermentables","otherAdditions") if k in fw}
        if "firstWortHops" in phase:virtual["firstWortHops"]=phase["firstWortHops"]
        before=len(errors);before_events=len(events)
        collect(virtual,p,None,"first_wort",True,True)
        for out in errors[before:]+events[before_events:]:
            path=out.get("path","")
            base=pointer(p)
            tail=path[len(base):]
            if tail.startswith("/fermentables/") or tail.startswith("/otherAdditions/"):
                out["path"]=base+"/firstWort"+tail
    spans=[]
    for i,phase in enumerate(recipe["process"]):
        p=("process",i);kind=phase["phase"];span=duration(phase,p)
        spans.append(span)
        if "id" in phase:
            if phase["id"] in seen:add("duplicate_phase_id",(*p,"id"),"Phase ID must be unique.")
            seen.add(phase["id"])
        if compile_events:
            event={"kind":"phase","path":pointer(p),"phase":kind,"durationMicros":span}
            if kind=="packaging":
                for field in ("container","temperature","carbonation"):
                    if field in phase:event[field]=phase[field]
            if kind=="conditioning" and packaging_index is not None:event["afterPackaging"]=True
            events.append(event)
        if kind in ("mash","lauter","boil","whirlpool","heat","souring") and cold:
            add("phase_order",(*p,"phase"),"Hot processing after alcoholic fermentation is outside the core profile.")
        if kind=="mash":
            if has_mash or i!=0:
                add("phase_order",(*p,"phase"),"One initial mash block is defined; reusing wort needs a separate profile.")
            has_mash=True
            collect(phase,p,None,kind,True)
            mash_material=has_possible_mash_material(phase.get("grist",[]))
            for j,rest in enumerate(phase.get("rests",[])):
                rp=(*p,"rests",j)
                hot=True
                mash_transition(rest,rp,mash_material)
                rest_span=mash_hold(rest,rp,"rest")
                collect(rest,rp,rest_span,"mash_rest")
                mash_material=mash_material or has_possible_mash_material(rest.get("fermentables",[]))
            if "mashOut" in phase:
                hot=True
                mop=(*p,"mashOut");mo=phase["mashOut"]
                mash_transition(mo,mop,mash_material)
                mash_hold(mo,mop,"mashOut")
        elif kind=="lauter":
            if not has_mash or any(pr["phase"] not in ("mash","lauter") for pr in recipe["process"][:i]):
                add("phase_order",(*p,"phase"),"Lautering or first-wort additions require the preceding mash process.")
            if "restingTime" in phase:time(phase["restingTime"],(*p,"restingTime"))
            if "sparge" in phase:collect(phase["sparge"],(*p,"sparge"),None,"sparge",True)
            first_wort_collect(phase,p)
        elif kind in ("boil","heat","whirlpool"):
            hot=True
            if kind=="boil":boils.append(i)
            collect(phase,p,span,kind)
        elif kind=="souring":
            if not hot or not any(pr["phase"]=="boil" for pr in recipe["process"][i+1:]):
                add("phase_order",(*p,"phase"),"Core kettle souring needs prior hot processing and a later boil.")
            collect(phase,p,span,kind)
        elif kind=="fermentation":
            if packaging_index is not None:
                add("phase_order",(*p,"phase"),"After the packaging checkpoint use conditioning; new bulk fermentation is outside this profile.")
            cold=True;fermentation=True
            collect(phase,p,span,kind)
        elif kind=="packaging":
            if not fermentation:
                add("phase_order",(*p,"phase"),"Packaging requires prior alcoholic fermentation.")
            if packaging_index is not None:
                add("phase_order",(*p,"phase"),"Only one packaging checkpoint for the same material stream is supported.")
            else:packaging_index=i
            cold=True
            collect(phase,p,None,kind,True)
        elif kind=="conditioning":
            if not fermentation:add("phase_order",(*p,"phase"),"Conditioning requires prior alcoholic fermentation.")
            if packaging_index is not None:
                for group in GROUPS:
                    if phase.get(group):
                        add("post_packaging_additions_unsupported",(*p,group),"Additions must occur before or at packaging in this profile.")
            cold=True
            collect(phase,p,span,kind)
        if "maximumDuration" in phase:
            maximum=time(phase["maximumDuration"],(*p,"maximumDuration"))
            if maximum is not None:
                for group in GROUPS:
                    for j,a in enumerate(phase.get(group,[])):
                        timing=a.get("timing")
                        if timing:
                            anchor,=timing
                            try:
                                if ticks(timing[anchor])>maximum:
                                    add("addition_outside_step",(*p,group,j,"timing"),"Offset exceeds the maximum phase duration.")
                            except ValueError:pass
    if not hot:add("missing_hot_process",("process",),"A hot cast-out target needs an actual hot-side process.")
    if not fermentable:add("missing_fermentable",("process",),"At least one fermentable addition is required.")
    if not fermentation or not pitched:add("missing_fermentation_culture",("process",),"At least one culture addition in alcoholic fermentation is required.")
    if "postBoilHopContact" in recipe:
        time(recipe["postBoilHopContact"]["duration"],("postBoilHopContact","duration"))
        if not boils:add("post_boil_without_boil",("postBoilHopContact",),"Post-boil contact needs a boil step.")
    # An explicit cold-hop timer may cross successive fermentation/conditioning phases.
    # An event-bound phase leaves the actual elapsed contact horizon unknown; do not infer.
    for i,elapsed,residence,path in pending_contacts:
        cold_spans=spans[i:packaging_index] if packaging_index is not None and i<packaging_index else spans[i:]
        if elapsed is not None and all(s is not None for s in cold_spans):
            if elapsed+residence>sum(cold_spans):
                add("contact_outside_process",(*path,"contactDuration"),"Contact duration ends beyond the declared cold-side process or the packaging checkpoint.")
    return sorted(errors,key=lambda e:(e["path"],e["code"],e["message"])),events

def validate(recipe,schema=None):
    if schema is None:schema=read_json(SCHEMA)
    return _validate(recipe,schema)[0]

def compile_plan(recipe,schema=None):
    """Symbolic events, not a second editable wire form or an equipment program."""
    if schema is None:schema=read_json(SCHEMA)
    errors,events=_validate(recipe,schema,True)
    if errors:return {"errors":errors,"events":[],"executionBlockers":[]}
    blockers=[]
    for i,p in enumerate(recipe["process"]):
        for _,path in mash_transitions(p,("process",i)):
            blockers.append(issue("mash_transition_requires_profile",path,"Execution needs an adapter that can handle this explicit mash transition."))
        if p["phase"]=="mash":
            holds=[(target,("process",i,"rests",j)) for j,target in enumerate(p.get("rests",[]))]
            if "mashOut" in p:holds.append((p["mashOut"],("process",i,"mashOut")))
            for target,path in holds:
                for field in ("rampDuration","endTemperature"):
                    if field in target:blockers.append(issue("mash_temperature_profile_required",(*path,field),"Execution needs an adapter supporting the explicit ramp or end-of-hold temperature."))
        if p["phase"]=="packaging":
            blockers.append(issue("packaging_requires_profile",("process",i),"Packaging and carbonation intent require an explicitly supported packaging profile and operator validation."))
        if "endCondition" in p:
            blockers.append(issue("event_bound_phase",("process",i,"endCondition"),"Execution needs a device/profile capable of observing this end condition."))
    for name,value in recipe.get("extensions",{}).items():
        if isinstance(value,dict) and value.get("mustUnderstand") is True:
            blockers.append(issue("unknown_required_extension",("extensions",name),"No compiler implementation is declared for this extension."))
    return {"errors":[],"events":events,"executionBlockers":blockers}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipes",type=Path,nargs="+")
    args=parser.parse_args();failed=False
    for path in args.recipes:
        try:errors=validate(read_json(path))
        except (ValueError,OSError) as exc:errors=[issue("invalid_json",[],str(exc))]
        failed|=bool(errors)
        print(json.dumps({"file":str(path),"valid":not errors,"errors":errors},ensure_ascii=False))
    return int(failed)

if __name__=="__main__":
    raise SystemExit(main())
