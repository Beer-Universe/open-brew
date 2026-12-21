"""Validate a prospective Open Brew 1.0 recipe; no network or data writes."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "v1.0.0/open-brew-1-0-0.schema.json"
ORDER = {kind: i for i, kind in enumerate(
    ("mash_in", "mash_rest", "mash_out", "sparge", "first_wort", "boil", "whirlpool", "fermentation", "conditioning")
)}
SECONDS = {"s": 1, "min": 60, "h": 3600, "d": 86400}
FORMATS = FormatChecker()

@FORMATS.checks("date-time", raises=ValueError)
def supported_timestamp(value):
    if not isinstance(value, str):
        return True
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", value):
        return False
    return datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None

def read_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f"non-JSON number: {value}")

    def real(value):
        from math import isfinite
        parsed = float(value)
        if not isfinite(parsed):
            raise ValueError("number out of range")
        return parsed

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=reject_constant, parse_float=real)

def pointer(path):
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in path)

def seconds(quantity):
    return quantity["value"] * SECONDS[quantity["unit"]]

def issue(code, path, detail):
    return {"code": code, "path": pointer(path), "message": detail}

def validate(recipe):
    if isinstance(recipe, dict) and recipe.get("openBrewVersion") == "1.0.0" and "brew" in recipe and "info" in recipe and "steps" not in recipe:
        return [issue("legacy_draft", [], "Earlier 1.0 draft; explicit migration required. Do not invent missing quantities or batch volume.")]
    schema = read_json(SCHEMA)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FORMATS)

    def format_error(violation):
        if violation.validator == "oneOf" and isinstance(violation.instance, dict):
            kind = violation.instance.get("kind")
            matching = next((i for i, branch in enumerate(violation.validator_value)
                             if branch.get("properties", {}).get("kind", {}).get("const") == kind), None)
            if matching is not None:
                refined = [e for e in violation.context if e.schema_path[0] == matching]
                if refined:
                    return [result for e in refined for result in format_error(e)]
        return [issue("schema", violation.absolute_path, violation.message)]

    errors = [result for error in validator.iter_errors(recipe) for result in format_error(error)]
    if errors:
        return sorted(errors, key=lambda e: (e["path"], e["message"]))

    if "postBoilHopContact" in recipe and not any(step["kind"] == "boil" for step in recipe["steps"]):
        errors.append(issue("post_boil_without_boil", ["postBoilHopContact"], "Post-boil contact needs a boil step."))
    prior = -1
    for i, step in enumerate(recipe["steps"]):
        kind = step["kind"]
        if ORDER[kind] < prior:
            errors.append(issue("phase_order", ["steps", i, "kind"], "Step is out of core process order."))
        prior = ORDER[kind]
        for j, addition in enumerate(step.get("additions", [])):
            timing = addition["timing"]
            offset = seconds(timing["offset"])
            p = ["steps", i, "additions", j, "timing"]
            if "duration" not in step:
                if timing["anchor"] != "step_start" or offset != 0:
                    errors.append(issue("untimed_step", p, "Only step_start + zero is defined for an untimed step."))
            elif offset > seconds(step["duration"]):
                errors.append(issue("addition_outside_step", p, "Addition offset exceeds step duration."))
    return errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipes", type=Path, nargs="+")
    args = parser.parse_args()
    failed = False
    for path in args.recipes:
        try:
            errors = validate(read_json(path))
        except (ValueError, OSError) as exc:
            errors = [issue("invalid_json", [], str(exc))]
        failed |= bool(errors)
        print(json.dumps({"file": str(path), "valid": not errors, "errors": errors}, ensure_ascii=False))
    return int(failed)

if __name__ == "__main__":
    sys.exit(main())
