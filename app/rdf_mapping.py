"""Map the RDF predicates of an FDP resource to the field keys of rules.json.

Pure Python (no RDF library): input is a list of (predicate_uri, value) pairs of ONE
resource; output is a metadata record that can be sent to POST /api/v1/validate.
"""
DCT = "http://purl.org/dc/terms/"
DCAT = "http://www.w3.org/ns/dcat#"
FDPO = "https://w3id.org/fdp/fdp-o#"
SKOS = "http://www.w3.org/2004/02/skos/core#"
FOAF = "http://xmlns.com/foaf/0.1/"
ODRL = "http://www.w3.org/ns/odrl/2/"

COMMON = {
    DCT + "title": "title",
    DCT + "description": "description",
    DCT + "hasVersion": "version",
    DCT + "license": "license",
    DCT + "language": "language",
    DCT + "publisher": "publisher",
    DCT + "rights": "rights",
    ODRL + "hasPolicy": "has_policy",
    DCAT + "contactPoint": "contact_point",
    SKOS + "ConceptScheme": "common_data_model",  # how the FDP stores 'common data model'
}

BY_LAYER = {
    "fdp": {
        FDPO + "metadataIssued": "metadata_issued",
        FDPO + "metadataModified": "metadata_modified",
        FDPO + "metadataIdentifier": "metadata_identifier",
        FDPO + "uiLanguage": "ui_language",
        DCAT + "startDate": "start_date",
        DCAT + "endDate": "end_date",
        DCAT + "endpointDescription": "endpoint_description",
    },
    "catalog": {
        FOAF + "homepage": "home_page",
        DCAT + "themeTaxonomy": "theme_taxonomy",
    },
    "dataset": {
        DCAT + "landingPage": "landing_page",
        DCAT + "keyword": "keyword",
        DCAT + "theme": "theme",
        DCT + "issued": "issued",
        DCT + "modified": "modified",
    },
    "distribution": {
        DCAT + "byteSize": "byte_size",
        DCT + "format": "format",
        DCAT + "mediaType": "media_type",
        DCAT + "downloadURL": "download_url",
        DCAT + "accessURL": "access_url",
        DCT + "issued": "issued",
        DCT + "modified": "modified",
    },
}
MULTI = {"keyword", "theme", "theme_taxonomy"}


def predicate_table(layer):
    table = dict(COMMON)
    table.update(BY_LAYER[layer])
    return table


def record_from_pairs(layer, pairs):
    """pairs: iterable of (predicate_uri, value_string). Returns {field_key: value}."""
    table = predicate_table(layer)
    record = {}
    for predicate, value in pairs:
        field = table.get(predicate)
        if field is None:
            continue
        if field in MULTI:
            record.setdefault(field, []).append(value)
        elif field not in record:
            record[field] = value
    return record
