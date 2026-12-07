"""Tests for app/checker.py (no web server needed)."""
import json
from pathlib import Path

from app.checker import check_metadata, normalize_key

DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "rules.json").read_text(encoding="utf-8"))


def by_field(response):
    return {item["field"]: item for item in response["results"]}


def test_normalize_key_accepts_manual_labels():
    assert normalize_key("Contact point") == "contact_point"
    assert normalize_key(" Media Type ") == "media_type"


def test_reports_the_wrong_line_with_help():
    r = check_metadata(DATA, "fdp", {"contact_point": "HDS@eepa.be"})
    item = by_field(r)["contact_point"]
    assert r["valid"] is False
    assert item["status"] == "FAIL"
    assert item["example_valid"] == "mailto:mailme@example.com"
    assert "mailto" in item["instruction"]


def test_correct_value_passes():
    r = check_metadata(DATA, "fdp", {"contact_point": "mailto:HDS@eepa.be"})
    assert by_field(r)["contact_point"]["status"] == "PASS"


def test_label_style_keys_work():
    r = check_metadata(DATA, "fdp", {"Contact point": "mailto:HDS@eepa.be"})
    assert by_field(r)["contact_point"]["status"] == "PASS"


def test_missing_required_field():
    r = check_metadata(DATA, "fdp", {})
    assert by_field(r)["license"]["status"] == "MISSING"
    assert by_field(r)["rights"]["status"] == "PASS"  # must be empty, and is


def test_leave_empty_field_with_value_fails():
    r = check_metadata(DATA, "fdp", {"rights": "all rights reserved"})
    assert by_field(r)["rights"]["status"] == "FAIL"
    assert r["valid"] is False


def test_unknown_field_gets_suggestion():
    r = check_metadata(DATA, "fdp", {"contact_pint": "mailto:a@b.org"})
    assert r["unknown_fields"][0]["field"] == "contact_pint"
    assert "contact_point" in r["unknown_fields"][0]["did_you_mean"]


def test_conditional_format_needs_access_url():
    ttl = "http://publications.europa.eu/resource/authority/file-type/RDF_TURTLE"
    without = check_metadata(DATA, "distribution", {})
    assert by_field(without)["format"]["status"] == "PASS"  # not required without access_url
    wrong = check_metadata(DATA, "distribution", {"access_url": "https://x.org/repositories/", "format": "ttl"})
    assert by_field(wrong)["format"]["status"] == "FAIL"
    right = check_metadata(DATA, "distribution", {"access_url": "https://x.org/repositories/", "format": ttl})
    assert by_field(right)["format"]["status"] == "PASS"
    missing = check_metadata(DATA, "distribution", {"access_url": "https://x.org/repositories/"})
    assert by_field(missing)["format"]["status"] == "MISSING"


def test_access_url_must_not_end_with_sparql():
    r = check_metadata(DATA, "distribution", {"access_url": "https://x.org/repositories/a/sparql"})
    assert by_field(r)["access_url"]["status"] == "FAIL"


def test_keywords_as_list():
    r = check_metadata(DATA, "dataset", {"theme": ["https://hxlstandard.org/vocab/human-trafficking", "Ethiopia"]})
    assert by_field(r)["theme"]["status"] == "FAIL"


def test_proposed_warnings_only_on_request():
    short = {"description": "Too short."}
    assert "warnings" not in check_metadata(DATA, "fdp", short)
    r = check_metadata(DATA, "fdp", short, include_proposed=True)
    assert any("shorter than 250" in w["warning"] for w in r["warnings"])
    assert by_field(r)["description"]["status"] == "NOT_CHECKABLE"  # warning, not an error


def test_summary_counts_add_up():
    r = check_metadata(DATA, "fdp", {"title": "EEPA FAIR Data Point"})
    assert sum(r["summary"].values()) == len(r["results"]) == 17


def test_system_filled_fields_are_not_required():
    r = check_metadata(DATA, "fdp", {})
    for key in ("metadata_issued", "metadata_identifier", "metadata_modified"):
        assert by_field(r)[key]["status"] == "NOT_CHECKABLE"
