"""Check a live FAIR Data Point against the central rules API.

Needs:  pip install rdflib
Usage (from the project root):
    python scripts/check_fdp.py https://fairdp.eepa.be/
    python scripts/check_fdp.py https://fairdp.eepa.be/ --depth 1 --limit 3
    python scripts/check_fdp.py <url> --local          # use the code in this repo, not the API
Each URL given is checked as the layer you say with --layer (default: fdp).
With --depth N the script follows catalog/dataset/distribution links (max --limit per level).
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import DCTERMS, FOAF

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.rdf_mapping import DCT, FDPO, record_from_pairs  # noqa: E402

API = "https://fdp-rules-api.onrender.com"
CHILD_PREDICATES = {
    "fdp": ("https://w3id.org/fdp/fdp-o#metadataCatalog", "catalog"),
    "catalog": ("http://www.w3.org/ns/dcat#dataset", "dataset"),
    "dataset": ("http://www.w3.org/ns/dcat#distribution", "distribution"),
}
MAX_BYTES = 2_000_000


def fetch_graph(url):
    request = Request(url, headers={"Accept": "text/turtle", "User-Agent": "fdp-rules-checker/0.1"})
    with urlopen(request, timeout=60) as response:
        body = response.read(MAX_BYTES)
    graph = Graph()
    graph.parse(data=body.decode("utf-8"), format="turtle")
    return graph


def value_of(graph, predicate, obj):
    if isinstance(obj, Literal):
        return str(obj)
    if str(predicate) == DCT + "publisher":
        name = graph.value(obj, FOAF.name)
        return str(name) if name is not None else str(obj)
    if str(predicate) == FDPO + "metadataIdentifier":
        ident = graph.value(obj, DCTERMS.identifier)
        return str(ident) if ident is not None else str(obj)
    return str(obj)


def pairs_and_children(graph, url, layer):
    subject = next((s for s in (URIRef(url), URIRef(url.rstrip("/"))) if (s, None, None) in graph), None)
    if subject is None:
        raise SystemExit(f"no RDF resource found for {url}")
    pairs, children = [], []
    child_pred = CHILD_PREDICATES.get(layer, (None, None))[0]
    for predicate, obj in graph.predicate_objects(subject):
        pairs.append((str(predicate), value_of(graph, predicate, obj)))
        if child_pred and str(predicate) == child_pred and isinstance(obj, URIRef):
            children.append(str(obj))
    return pairs, sorted(children)


def validate(layer, record, local, include_proposed):
    if local:
        from app.checker import check_metadata
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "rules.json").read_text(encoding="utf-8"))
        return check_metadata(data, layer, record, include_proposed)
    body = json.dumps({"layer": layer, "metadata": record}).encode()
    suffix = "?include_proposed=true" if include_proposed else ""
    request = Request(f"{API}/api/v1/validate{suffix}", data=body,
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=90) as response:
        return json.loads(response.read())


def report(url, layer, result):
    print(f"\n=== {layer.upper()}  {url}")
    print("valid:", result["valid"], "| summary:", result["summary"])
    for item in result["results"]:
        if item["status"] in ("FAIL", "MISSING"):
            print(f"  {item['status']:<8} {item['field']:<20} {item['reason']}")
            print(f"           rule: {item['instruction']}")
            if "your_value" in item:
                print(f"           your value: {item['your_value']}")
    for unknown in result["unknown_fields"]:
        print("  unknown field:", unknown)
    for warning in result.get("warnings", []):
        print(f"  WARNING  {warning['field']:<20} {warning['warning']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--layer", default="fdp", choices=["fdp", "catalog", "dataset", "distribution"])
    parser.add_argument("--depth", type=int, default=0)
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--proposed", action="store_true", help="also show warnings from proposed constraints")
    args = parser.parse_args()

    queue = [(args.url, args.layer, 0)]
    while queue:
        url, layer, level = queue.pop(0)
        graph = fetch_graph(url)
        pairs, children = pairs_and_children(graph, url, layer)
        record = record_from_pairs(layer, pairs)
        report(url, layer, validate(layer, record, args.local, args.proposed))
        if level < args.depth and layer in CHILD_PREDICATES:
            child_layer = CHILD_PREDICATES[layer][1]
            queue += [(child, child_layer, level + 1) for child in children[: args.limit]]


if __name__ == "__main__":
    main()
