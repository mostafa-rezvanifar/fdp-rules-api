"""Tests for app/validator.py (no web server needed)."""
import json
from pathlib import Path

from app.validator import validate

DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "rules.json").read_text(encoding="utf-8"))


def rule(layer, field):
    return DATA["layers"][layer]["fields"][field]


def status(layer, field, actual):
    return validate(rule(layer, field), actual)[0]


def test_contact_point_without_mailto_fails():
    assert status("fdp", "contact_point", "HDS@eepa.be") == "FAIL"


def test_contact_point_with_mailto_passes():
    assert status("fdp", "contact_point", "mailto:HDS@eepa.be") == "PASS"


def test_language_html_suffix_fails():
    assert status("fdp", "language", "https://id.loc.gov/vocabulary/iso639-1/en.html") == "FAIL"


def test_language_manual_example_passes():
    assert status("fdp", "language", "http://id.loc.gov/vocabulary/iso639-1/en") == "PASS"


def test_version_float_from_spreadsheet_passes():
    assert status("fdp", "version", 1.1) == "PASS"


def test_version_without_minor_fails():
    assert status("fdp", "version", "1") == "FAIL"


def test_license_fixed_value():
    assert status("fdp", "license", "https://opensource.org/license/MIT") == "PASS"
    assert status("fdp", "license", "MIT") == "FAIL"


def test_leave_empty():
    assert status("fdp", "rights", None) == "PASS"
    assert status("fdp", "rights", "something") == "FAIL"


def test_missing_required_value_is_not_recorded():
    assert status("catalog", "home_page", None) == "NOT_RECORDED"


def test_placeholder_is_not_recorded():
    assert status("fdp", "title", "Click on Note") == "NOT_RECORDED"


def test_free_text_needs_human_review():
    assert status("catalog", "title", "Example Dataset") == "NOT_CHECKABLE"


def test_conditional_fixed_value_is_not_checkable_when_condition_unknown():
    assert status("distribution", "format", "ttl, rdf+xml, json-ld") == "NOT_CHECKABLE"


def test_date_formats():
    assert status("fdp", "metadata_modified", "28-08-2026") == "PASS"
    assert status("fdp", "metadata_modified", "yesterday") == "FAIL"


def test_undefined_field():
    undefined = DATA["layers"]["catalog"]["undefined_fields"]["conforms_to"]
    assert validate(undefined, "Catalog Profile")[0] == "NOT_CHECKABLE"
