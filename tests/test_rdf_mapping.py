"""Tests for app/rdf_mapping.py using values read from the real EEPA FDP (RDF/Turtle)."""
import json
from pathlib import Path

from app.checker import check_metadata
from app.rdf_mapping import record_from_pairs

DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "rules.json").read_text(encoding="utf-8"))
DCT, DCAT = "http://purl.org/dc/terms/", "http://www.w3.org/ns/dcat#"
SKOS = "http://www.w3.org/2004/02/skos/core#"
FDPO = "https://w3id.org/fdp/fdp-o#"
HDS = "https://bioportal.bioontology.org/ontologies/HDS"
MIT = "https://opensource.org/license/MIT"
EN = "http://id.loc.gov/vocabulary/iso639-1/en"

EEPA_FDP = [
    (DCT + "language", EN), (DCT + "license", MIT), (DCAT + "contactPoint", "HDS@eepa.be"),
    (DCT + "hasVersion", "1.1"), (DCT + "publisher", "Example Publisher"), (DCT + "title", "EEPA FAIR Data Point"),
    (SKOS + "ConceptScheme", HDS), (FDPO + "metadataIssued", "2025-07-18T14:31:18.539Z"),
    (FDPO + "metadataModified", "2026-08-28T08:56:04.922Z"),
    (FDPO + "metadataIdentifier", "https://fairdp.eepa.be"), (DCAT + "endpointURL", "https://fairdp.eepa.be"),
]
EEPA_DISTRIBUTION = [
    (DCT + "language", EN), (DCT + "license", MIT), (DCAT + "contactPoint", "HDS@eepa.be"),
    (DCAT + "mediaType", "Allegrograph"),
    (DCAT + "accessURL", "https://ag1jdz6nqkhfjj72.allegrograph.cloud/repositories/DT01"),
    (DCT + "title", "DT01"), (DCT + "hasVersion", "1.1"), (DCT + "publisher", "Example Publisher"),
    (SKOS + "ConceptScheme", HDS), (DCT + "issued", "2025-12-09T23:00:00.000Z"),
]
EEPA_DATASET = [
    (DCT + "language", EN), (DCT + "license", MIT), (DCAT + "contactPoint", "HDS@eepa.be"),
    (DCAT + "keyword", "Eritrea"), (DCAT + "keyword", "Ransom"),
    (DCAT + "theme", "https://dbpedia.org/page/Ethiopia"), (DCAT + "theme", "https://dbpedia.org/page/Eritrea"),
    (DCT + "title", "Example Dataset"), (DCT + "hasVersion", "1.1"), (DCT + "publisher", "Example Publisher"),
    (SKOS + "ConceptScheme", HDS), (DCT + "issued", "2025-12-09T23:00:00.000Z"),
]


def statuses(layer, pairs):
    response = check_metadata(DATA, layer, record_from_pairs(layer, pairs))
    return {item["field"]: item["status"] for item in response["results"]}


def test_mapping_uses_field_keys_and_ignores_other_predicates():
    record = record_from_pairs("fdp", EEPA_FDP)
    assert record["contact_point"] == "HDS@eepa.be"
    assert record["common_data_model"] == HDS
    assert "endpointURL" not in record and DCAT + "endpointURL" not in record


def test_multi_valued_predicates_become_lists():
    record = record_from_pairs("dataset", EEPA_DATASET)
    assert record["keyword"] == ["Eritrea", "Ransom"]
    assert len(record["theme"]) == 2


def test_real_eepa_fdp_only_contact_point_fails():
    result = statuses("fdp", EEPA_FDP)
    assert [f for f, s in result.items() if s == "FAIL"] == ["contact_point"]
    assert result["language"] == "PASS" and result["license"] == "PASS"


def test_real_eepa_distribution_problems():
    result = statuses("distribution", EEPA_DISTRIBUTION)
    assert result["media_type"] == "FAIL"      # 'Allegrograph' instead of the IANA turtle URI
    assert result["format"] == "MISSING"       # access_url is filled, so format is required
    assert result["contact_point"] == "FAIL"
    assert result["access_url"] == "PASS"
    assert result["modified"] == "NOT_CHECKABLE"
    assert result["issued"] == "NOT_CHECKABLE"


def test_real_eepa_dataset_theme_uris_pass():
    result = statuses("dataset", EEPA_DATASET)
    assert result["theme"] == "PASS"
    assert result["keyword"] == "NOT_CHECKABLE"
    assert result["contact_point"] == "FAIL"


def test_iso_datetime_is_accepted_as_date():
    pairs = [(DCT + "modified", "2026-04-22T09:06:28.445Z")]
    assert statuses("dataset", pairs)["modified"] == "PASS"
