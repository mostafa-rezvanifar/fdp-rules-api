"""Checks on data/rules.json itself (no web server needed)."""
import json
import re
from pathlib import Path

import pytest

RULES_PATH = Path(__file__).resolve().parent.parent / "data" / "rules.json"
DATA = json.loads(RULES_PATH.read_text(encoding="utf-8"))
ALL_FIELDS = [
    (layer, name, rule)
    for layer, layer_data in DATA["layers"].items()
    for name, rule in layer_data["fields"].items()
]
ALLOWED_TYPES = set(DATA["rule_types"])


def test_field_counts_per_layer():
    counts = {k: len(v["fields"]) for k, v in DATA["layers"].items()}
    assert counts == {"fdp": 17, "catalog": 11, "dataset": 15, "distribution": 17}


def test_total_is_60():
    assert len(ALL_FIELDS) == 60


@pytest.mark.parametrize("layer,name,rule", ALL_FIELDS)
def test_rule_type_is_known(layer, name, rule):
    assert rule["rule_type"] in ALLOWED_TYPES


@pytest.mark.parametrize("layer,name,rule", ALL_FIELDS)
def test_rule_id_matches_position(layer, name, rule):
    assert rule["id"] == f"{layer}.{name}"


@pytest.mark.parametrize("layer,name,rule", ALL_FIELDS)
def test_every_rule_has_audit_reference(layer, name, rule):
    assert rule.get("audit_refs"), f"{layer}.{name} has no audit row"


@pytest.mark.parametrize(
    "layer,name,rule", [f for f in ALL_FIELDS if f[2]["rule_type"] == "pattern"]
)
def test_patterns_compile_and_examples_behave(layer, name, rule):
    pattern = re.compile(rule["pattern"])
    valid = rule.get("example_valid")
    invalid = rule.get("example_invalid")
    if valid:
        assert pattern.match(valid), f"valid example rejected: {valid}"
    if invalid:
        assert not pattern.match(invalid), f"invalid example accepted: {invalid}"


@pytest.mark.parametrize(
    "layer,name,rule", [f for f in ALL_FIELDS if f[2]["rule_type"] == "fixed_value"]
)
def test_fixed_values_are_set(layer, name, rule):
    assert rule["value"]


def test_description_constraints_exist_in_all_layers():
    for layer in DATA["layers"]:
        c = DATA["layers"][layer]["fields"]["description"]["proposed_constraints"]
        assert (c["min_chars"], c["max_chars"]) == (250, 500)
        assert c["first_sentence_max_chars"] == 150
        assert c["source"] == "my_proposal"
