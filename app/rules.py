"""Pure helper functions for the rules file (no web framework in here)."""
import copy
import hashlib
import json
from pathlib import Path

LAYER_ORDER = ["fdp", "catalog", "dataset", "distribution"]


def load_rules(path):
    """Read rules.json and return (data, sha256 of the file bytes)."""
    raw = Path(path).read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def strip_proposed(obj):
    """Return a deep copy without any 'proposed_constraints' blocks.

    Proposed constraints are not approved yet, so by default the API
    only serves the rules that come from the instruction manual.
    """
    obj = copy.deepcopy(obj)

    def walk(node):
        if isinstance(node, dict):
            node.pop("proposed_constraints", None)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(obj)
    return obj


def get_layer(data, layer):
    """Return the layer dict, or None if the layer does not exist."""
    return data["layers"].get(layer)


def get_field(data, layer, field):
    """Return the field rule (normal or undefined field), or None."""
    layer_data = get_layer(data, layer)
    if layer_data is None:
        return None
    if field in layer_data["fields"]:
        return layer_data["fields"][field]
    return layer_data.get("undefined_fields", {}).get(field)


def count_fields(data):
    return sum(len(layer["fields"]) for layer in data["layers"].values())
