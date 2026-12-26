"""Strict, explicit translation between the pinned historical formats and grouped 1.0.0 draft.

Conversion is not a second canonical store. Unrepresentable data raise structured
diagnostics; originals and incomplete imports belong in a separate review archive.
Omitted and empty ingredient lists have the same meaning.
"""
from copy import deepcopy
try:
    from .validate_open_brew import read_json,validate,_schema_errors,issue,ticks,VERSION,SCHEMA,RC1_VERSION,RC1_SCHEMA,RC2_VERSION,RC2_SCHEMA,HISTORICAL,mash_transitions,INGREDIENT_FACTS
except ImportError:
    from validate_open_brew import read_json,validate,_schema_errors,issue,ticks,VERSION,SCHEMA,RC1_VERSION,RC1_SCHEMA,RC2_VERSION,RC2_SCHEMA,HISTORICAL,mash_transitions,INGREDIENT_FACTS

FLAT_SCHEMA=HISTORICAL/"flat-draft.schema.json"
ORDER={name:i for i,name in enumerate(("mash_in","mash_rest","mash_out","sparge","first_wort","boil","whirlpool","fermentation","conditioning"))}
INFO_KEYS=("name","summary","description","author","createdAt","updatedAt")
ROOT_KEYS=("recipeId","revision","batch","targets","extensions","postBoilHopContact")
GROUP_KIND={"grist":"fermentable","fermentables":"fermentable","cultures":"culture","hops":"hop","otherAdditions":"other","firstWortHops":"hop"}
CANONICAL_GROUPS=("grist","fermentables","cultures","hops","otherAdditions")
DEFAULT_TIMING={"afterStart":{"value":0,"unit":"min"}}

class ConversionError(ValueError):
    def __init__(self,issues):
        self.issues=issues
        super().__init__("; ".join(f"{e['code']}:{e['path']}" for e in issues))

def fail(code,path,message):
    raise ConversionError([issue(code,path,message)])

def copy_keys(src,keys):
    return {k:deepcopy(src[k]) for k in keys if k in src}

def _validate_flat(recipe,flat_schema):
    errors=_schema_errors(flat_schema,recipe)
    if errors:raise ConversionError(errors)
    previous=-1
    for i,step in enumerate(recipe["steps"]):
        p=("steps",i);kind=step["kind"]
        rank=ORDER[kind]
        if rank<previous:
            fail("phase_order",(*p,"kind"),"The previous flat profile cannot represent this phase sequence.")
        previous=rank
        try:
            span=ticks(step["duration"]) if "duration" in step else None
        except ValueError:fail("time_precision",(*p,"duration"),"Time exceeds the exact representable range.")
        for j,a in enumerate(step.get("additions",[])):
            q=(*p,"additions",j,"timing")
            try:offset=ticks(a["timing"]["offset"])
            except ValueError:fail("time_precision",(*q,"offset"),"Time exceeds the exact representable range.")
            if span is None and (a["timing"]["anchor"]!="step_start" or offset!=0):
                fail("untimed_step",q,"Untimed addition must begin at step start (zero).")
            if span is not None and offset>span:
                fail("addition_outside_step",q,"Addition offset exceeds duration.")
    if "postBoilHopContact" in recipe and not any(s["kind"]=="boil" for s in recipe["steps"]):
        fail("post_boil_without_boil",("postBoilHopContact",),"Post-boil contact needs a boil step.")

def _move_additions(step,path,initial=False,untimed=False):
    """Emit typed groups, preserving original interleaving via optional order."""
    out={}
    original=step.get("additions",[])
    kinds={v:k for k,v in GROUP_KIND.items() if k not in ("grist","firstWortHops")}
    if initial:kinds["fermentable"]="grist"
    original_order=[]
    for j,a in enumerate(original):
        kind=a["kind"]
        if kind!="hop" and "alphaAcid" in a:
            fail("unsupported_ingredient_field",(*path,"additions",j,"alphaAcid"),"Alpha-acid content is only defined on hops.")
        if kind=="culture" and step["kind"] not in ("fermentation","conditioning"):
            fail("unsupported_culture_placement",(*path,"additions",j),"Hot-side culture cannot be silently reinterpreted as fermentation or souring.")
        fields=deepcopy(a)
        fields.pop("kind")
        old_timing=fields.pop("timing")
        fields["timing"]={"afterStart" if old_timing["anchor"]=="step_start" else "beforeEnd":old_timing["offset"]}
        if (untimed or kind=="culture") and fields["timing"]==DEFAULT_TIMING:
            fields.pop("timing")
        group=kinds[kind]
        out.setdefault(group,[]).append(fields)
        original_order.append((group,fields))
    grouped_order=[g for g in CANONICAL_GROUPS for _ in out.get(g,[])]
    if [g for g,_ in original_order]!=grouped_order:
        for index,(_,a) in enumerate(original_order):a["order"]=index
    return {g:out[g] for g in CANONICAL_GROUPS if g in out}

def _pinned_schema(path,supplied=None):
    pinned=read_json(path)
    if supplied is not None and supplied!=pinned:
        fail("unsupported_schema_pin",(),"Use the exact historical/current schema selected by the explicit adapter.")
    return pinned

def draft_to_rc(recipe,flat_schema=None,hybrid_schema=None):
    """Historical flat -> RC1. Keep this explicit adapter for regression and migration."""
    if not isinstance(recipe,dict) or recipe.get("openBrewVersion")!="1.0.0" or "steps" not in recipe or "process" in recipe or "info" in recipe:
        fail("unsupported_source_format",(),"Expected the explicitly pinned flat 1.0.0 draft (not the older fixed-phase or mixed document).")
    flat_schema=_pinned_schema(FLAT_SCHEMA,flat_schema)
    hybrid_schema=_pinned_schema(RC1_SCHEMA,hybrid_schema)
    _validate_flat(recipe,flat_schema)
    out={"openBrewVersion":RC1_VERSION,**copy_keys(recipe,("recipeId","revision")),"info":copy_keys(recipe,INFO_KEYS),**copy_keys(recipe,("batch","targets","extensions","postBoilHopContact")),"process":[]}
    phases=out["process"]
    for i,s in enumerate(recipe["steps"]):
        p=("steps",i);kind=s["kind"]
        if kind=="mash_in":
            phases.append({"phase":"mash",**copy_keys(s,("water","label","description")),**_move_additions(s,p,True,True)})
        elif kind=="mash_rest":
            if not phases or phases[-1]["phase"]!="mash" or "mashOut" in phases[-1]:
                fail("unsupported_mash_structure",p,"Mash rest requires an open initial mash block.")
            phases[-1].setdefault("rests",[]).append({**copy_keys(s,("temperature","duration","label","description")),**_move_additions(s,p)})
        elif kind=="mash_out":
            if not phases or phases[-1]["phase"]!="mash" or "mashOut" in phases[-1]:
                fail("unsupported_mash_structure",p,"One mash-out inside the initial mash block is defined.")
            phases[-1]["mashOut"]=copy_keys(s,("temperature","duration","label","description"))
        elif kind=="sparge":
            phases.append({"phase":"lauter","sparge":{**copy_keys(s,("water","temperature","label","description")),**_move_additions(s,p,untimed=True)}})
        elif kind=="first_wort":
            if not phases or phases[-1]["phase"]!="lauter" or "firstWort" in phases[-1] or "firstWortHops" in phases[-1]:
                phases.append({"phase":"lauter"})
            fields=_move_additions(s,p,untimed=True)
            hops=fields.pop("hops",None)
            fw={**copy_keys(s,("label","description")),**fields}
            if hops is not None:phases[-1]["firstWortHops"]=hops
            if fw or hops is None:phases[-1]["firstWort"]=fw
        else:
            phases.append({"phase":kind,**copy_keys(s,("label","description","duration","temperature")),**_move_additions(s,p)})
    errors=validate(out,hybrid_schema)
    if errors:raise ConversionError(errors)
    return out

def _legacy_additions(s,p,first=False):
    records=[]
    for group in CANONICAL_GROUPS:
        values=s.get(group,[])
        if first and group=="hops":
            values=s.get("firstWortHops",[])
            actual="firstWortHops"
        else:actual=group
        for j,a in enumerate(values):
            path=(*p,"firstWort",actual,j) if first and group!="hops" else (*p,actual,j)
            fields=deepcopy(a)
            for field in INGREDIENT_FACTS:
                if field in fields:
                    fail("unsupported_hybrid_field",(*path,field),"This ingredient fact has no field in the pinned flat draft.")
            if "contactDuration" in fields:
                fail("unsupported_hybrid_field",(*path,"contactDuration"),"The flat draft has no independent hop-contact duration.")
            idx=fields.pop("order",None)
            timing=fields.pop("timing",DEFAULT_TIMING)
            anchor,=timing
            fields["timing"]={"anchor":"step_start" if anchor=="afterStart" else "step_end","offset":deepcopy(timing[anchor])}
            records.append((idx,{"kind":GROUP_KIND[group],**fields}))
    if any(idx is not None for idx,_ in records):records.sort(key=lambda e:e[0])
    return [fields for _,fields in records]

def _append(out,kind,fields,additions=None):
    row={"kind":kind,**fields}
    if additions:row["additions"]=additions
    out.append(row)

def _require_legacy_mash_representation(recipe):
    for i,s in enumerate(recipe["process"]):
        for _,path in mash_transitions(s,("process",i)):
            fail("unsupported_mash_transition",path,"The target contract cannot preserve this mash transition.")

def _change_version(recipe,source,target,version,require_no_mash_transition=False):
    errors=validate(recipe,read_json(source))
    if errors:raise ConversionError(errors)
    if require_no_mash_transition:_require_legacy_mash_representation(recipe)
    result={**deepcopy(recipe),"openBrewVersion":version}
    errors=validate(result,read_json(target))
    if errors:raise ConversionError(errors)
    return result

def rc1_to_rc2(recipe):
    return _change_version(recipe,RC1_SCHEMA,RC2_SCHEMA,RC2_VERSION)

def rc2_to_rc1(recipe):
    return _change_version(recipe,RC2_SCHEMA,RC1_SCHEMA,RC1_VERSION,True)

def rc1_to_current(recipe):
    return _change_version(recipe,RC1_SCHEMA,SCHEMA,VERSION)

def rc2_to_current(recipe):
    return _change_version(recipe,RC2_SCHEMA,SCHEMA,VERSION)

def current_to_rc1(recipe):
    return _change_version(recipe,SCHEMA,RC1_SCHEMA,RC1_VERSION,True)

def current_to_rc2(recipe):
    return _change_version(recipe,SCHEMA,RC2_SCHEMA,RC2_VERSION)

def flat_to_current(recipe,flat_schema=None,current_schema=None):
    _pinned_schema(SCHEMA,current_schema)
    return rc1_to_current(draft_to_rc(recipe,flat_schema))

def rc_to_draft(recipe,flat_schema=None,hybrid_schema=None):
    """Explicit flat export from current; historical sources require their exact pin."""
    if hybrid_schema is None:hybrid_schema=read_json(SCHEMA)
    else:
        matched=next((pin for pin in (SCHEMA,RC1_SCHEMA,RC2_SCHEMA) if hybrid_schema==read_json(pin)),None)
        if matched is None:
            fail("unsupported_schema_pin",(),"Source must be a selected exact current/RC1/RC2 schema.")
        hybrid_schema=read_json(matched)
    errors=validate(recipe,hybrid_schema)
    if errors:raise ConversionError(errors)
    if "water" in recipe.get("targets",{}):
        fail("unsupported_water_target",("targets","water"),"The flat draft has no brewing-water target field.")
    _require_legacy_mash_representation(recipe)
    flat_schema=_pinned_schema(FLAT_SCHEMA,flat_schema)
    for k in ("style","source"):
        if k in recipe["info"]:
            fail("unsupported_hybrid_field",("info",k),"The flat draft has no field for this metadata; a target-specific adapter may explicitly map it.")
    out={"openBrewVersion":"1.0.0",**copy_keys(recipe,ROOT_KEYS),**copy_keys(recipe["info"],INFO_KEYS),"steps":[]}
    steps=out["steps"]
    for i,s in enumerate(recipe["process"]):
        p=("process",i);kind=s["phase"]
        if kind in ("heat","souring","packaging"):
            fail("unsupported_hybrid_phase",(*p,"phase"),"This phase has no flat-draft representation.")
        for k in ("id","endCondition","maximumDuration","purpose","restingTime"):
            if k in s:
                fail("unsupported_hybrid_field",(*p,k),"This field has no flat-draft representation.")
        if kind=="boil" and "water" in s:
            fail("unsupported_hybrid_field",(*p,"water"),"The flat draft cannot represent added boil water.")
        if kind=="mash":
            _append(steps,"mash_in",copy_keys(s,("water","label","description")),_legacy_additions(s,p))
            for j,r in enumerate(s.get("rests",[])):
                for key in ("rampDuration","endTemperature"):
                    if key in r:fail("unsupported_hybrid_field",(*p,"rests",j,key),"The flat draft has no separate ramp or end-of-hold temperature.")
                _append(steps,"mash_rest",copy_keys(r,("temperature","duration","label","description")),_legacy_additions(r,(*p,"rests",j)))
            if "mashOut" in s:
                for key in ("rampDuration","endTemperature"):
                    if key in s["mashOut"]:fail("unsupported_hybrid_field",(*p,"mashOut",key),"The flat draft has no separate ramp or end-of-hold temperature.")
                _append(steps,"mash_out",copy_keys(s["mashOut"],("temperature","duration","label","description")))
        elif kind=="lauter":
            for k in ("label","description"):
                if k in s:fail("unsupported_hybrid_field",(*p,k),"Top-level lauter metadata has no exact flat representation.")
            if "sparge" in s:_append(steps,"sparge",copy_keys(s["sparge"],("water","temperature","label","description")),_legacy_additions(s["sparge"],(*p,"sparge")))
            if "firstWort" in s or "firstWortHops" in s:
                fw={**s.get("firstWort",{})}
                if "firstWortHops" in s:fw["firstWortHops"]=s["firstWortHops"]
                _append(steps,"first_wort",copy_keys(fw,("label","description")),_legacy_additions(fw,p,True))
        else:
            _append(steps,kind,copy_keys(s,("temperature","duration","label","description")),_legacy_additions(s,p))
    _validate_flat(out,flat_schema)
    return out
