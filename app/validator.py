"""Check one actual metadata value against one rule from rules.json.

Pure Python, no web framework. Possible statuses:
  PASS           the value follows the rule
  FAIL           the value breaks the rule
  NOT_RECORDED   no usable value was given, so nothing can be verified
  NOT_CHECKABLE  the manual gives no machine-checkable constraint (human review)
"""
import re
from datetime import datetime

PLACEHOLDERS = {"click on note", "n/a", "-"}
DATE_FORMATS = ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y")


def normalize(actual):
    """Turn a spreadsheet cell or JSON value into a clean string ('' = empty).

    A list (several keywords/themes) becomes one item per line.
    """
    if actual is None:
        return ""
    if isinstance(actual, (list, tuple)):
        return "\n".join(str(item).strip() for item in actual if str(item).strip())
    return str(actual).strip()


def is_date(text):
    """dd-mm-yyyy, yyyy-mm-dd, dd/mm/yyyy or an ISO date-time like 2025-12-09T23:00:00.000Z."""
    for fmt in DATE_FORMATS:
        try:
            datetime.strptime(text, fmt)
            return True
        except ValueError:
            continue
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def split_items(text):
    return [part.strip() for part in re.split(r"[\n,;]+", text) if part.strip()]


def validate(rule, actual, context=None):
    """Return (status, reason).

    `context` (optional) is the whole submitted metadata of the layer as a dict
    {field_key: value}. It is needed for conditional rules, e.g. Format and
    Media Type only apply if Access URL is filled.
    """
    text = normalize(actual)
    rtype = rule["rule_type"]

    if rtype == "undefined":
        return "NOT_CHECKABLE", "field is shown by the platform but not defined in the manual"

    if rtype == "leave_empty":
        if text == "":
            return "PASS", "empty, as the manual requires"
        return "FAIL", "manual says leave empty, but a value is present"

    if rtype == "fixed_value" and rule.get("condition") and context is not None:
        needed = rule["condition"].split(" is filled")[0].strip()
        if normalize(context.get(needed)) == "":
            if text == "":
                return "PASS", f"not required: {needed} is empty"
            return "NOT_CHECKABLE", f"given, but the rule only applies when {needed} is filled"

    if text == "":
        return "NOT_RECORDED", "no actual value recorded, so the rule cannot be verified"
    if text.lower() in PLACEHOLDERS:
        return "NOT_RECORDED", f"placeholder '{text}' instead of the real value"

    if rtype == "automatic":
        return "NOT_CHECKABLE", "system-generated; the manual defines no expected form"

    if rtype == "date":
        if is_date(text):
            return "PASS", "is a valid date (the manual defines no format)"
        return "FAIL", "not a recognisable date"

    if rtype == "fixed_value":
        if text == rule["value"]:
            return "PASS", "equals the fixed value"
        if rule.get("condition") and context is None:
            return "NOT_CHECKABLE", f"rule only applies if {rule['condition']}, which is not recorded"
        return "FAIL", f"expected exactly {rule['value']}"

    if rtype == "pattern":
        pattern = re.compile(rule["pattern"])
        items = split_items(text) if rule.get("min_items") else [text]
        bad = [item for item in items if not pattern.match(item)]
        if bad:
            return "FAIL", f"does not match the required pattern: {bad[0]}"
        return "PASS", "matches the required pattern"

    if rtype == "free_text":
        return "NOT_CHECKABLE", "filled in, but the manual gives no machine-checkable constraint (human review)"

    return "NOT_CHECKABLE", f"unknown rule type {rtype}"


def proposed_warnings(rule, actual):
    """Warnings from the PROPOSED (not yet approved) constraints of a rule."""
    constraints = rule.get("proposed_constraints")
    text = normalize(actual)
    if not constraints or text == "":
        return []
    warnings = []
    low, high = constraints.get("min_chars"), constraints.get("max_chars")
    if low and len(text) < low:
        warnings.append(f"proposed: shorter than {low} characters ({len(text)})")
    if high and len(text) > high:
        warnings.append(f"proposed: longer than {high} characters ({len(text)})")
    first_limit = constraints.get("first_sentence_max_chars")
    if first_limit:
        first = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)[0]
        if len(first) > first_limit:
            warnings.append(f"proposed: first sentence is {len(first)} characters (max {first_limit})")
    return warnings
