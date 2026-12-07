"""Validate a whole metadata record of one layer against rules.json (no web framework)."""
import difflib
import re

from app.validator import normalize, proposed_warnings, validate

MAX_SHOWN = 200


def normalize_key(key):
    """'Contact point' -> 'contact_point' (so apps may use the manual's labels)."""
    return re.sub(r"[^a-z0-9]+", "_", str(key).strip().lower()).strip("_")


def check_metadata(data, layer, metadata, include_proposed=False):
    layer_data = data["layers"][layer]
    fields = layer_data["fields"]
    undefined = layer_data.get("undefined_fields", {})

    provided = {}
    for key, value in metadata.items():
        provided[normalize_key(key)] = value
    context = {k: v for k, v in provided.items()}

    results, warnings = [], []
    for key, rule in fields.items():
        value = provided.get(key)
        status, reason = validate(rule, value, context)
        if status == "NOT_RECORDED":
            if rule["rule_type"] in ("automatic", "date"):
                status, reason = "NOT_CHECKABLE", "set by the platform; not required from the app"
            else:
                status, reason = "MISSING", "no value provided"
        item = {"field": key, "rule_id": rule["id"], "status": status, "reason": reason}
        if status in ("FAIL", "MISSING"):
            item["instruction"] = rule["instruction"]
            if rule.get("example_valid"):
                item["example_valid"] = rule["example_valid"]
            if rule.get("value"):
                item["expected_value"] = rule["value"]
        if status == "FAIL":
            item["your_value"] = normalize(value)[:MAX_SHOWN]
        results.append(item)
        if include_proposed:
            for text in proposed_warnings(rule, value):
                warnings.append({"field": key, "rule_id": rule["id"], "warning": text})

    for key, rule in undefined.items():
        if key in provided:
            status, reason = validate(rule, provided[key], context)
            results.append({"field": key, "rule_id": f"{layer}.{key}", "status": status, "reason": reason})

    known = set(fields) | set(undefined)
    unknown = []
    for key in provided:
        if key not in known:
            unknown.append({"field": key, "did_you_mean": difflib.get_close_matches(key, list(known), n=3, cutoff=0.6)})

    summary = {"PASS": 0, "FAIL": 0, "MISSING": 0, "NOT_CHECKABLE": 0}
    for item in results:
        summary[item["status"]] += 1

    response = {
        "rules_version": data["version"],
        "layer": layer,
        "valid": summary["FAIL"] == 0,
        "summary": summary,
        "results": results,
        "unknown_fields": unknown,
    }
    if include_proposed:
        response["warnings"] = warnings
    return response
