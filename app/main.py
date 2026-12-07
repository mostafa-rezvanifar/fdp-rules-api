"""Central, read-only API that serves the FDP metadata rules."""
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.checker import check_metadata
from app.rules import (
    LAYER_ORDER,
    count_fields,
    get_field,
    get_layer,
    load_rules,
    strip_proposed,
)
from app.security import RateLimitMiddleware

RULES_PATH = Path(__file__).resolve().parent.parent / "data" / "rules.json"
DATA, SHA256 = load_rules(RULES_PATH)
RATE_LIMIT_PER_MINUTE = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "60"))
MAX_VALUE_CHARS = 20000
STATIC_DIR = Path(__file__).resolve().parent / "static"
PAGE_HEADERS = {
    # the page only loads its own files and talks to this same server
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
}

app = FastAPI(
    title="FDP Metadata Rules API",
    description="Serves the metadata rules of the FAIR Data Point (instruction manual) "
                "for all four layers (GET), and checks a submitted metadata record "
                "against them (POST /api/v1/validate). Nothing is stored.",
    version=DATA["version"],
)


def not_found(message, **details):
    return JSONResponse(status_code=404, content={"error": message, **details})


def prepare(payload, include_proposed):
    return payload if include_proposed else strip_proposed(payload)


@app.middleware("http")
async def add_standard_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Rules-Version"] = DATA["version"]
    response.headers["ETag"] = f'"{SHA256}"'
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


# Middleware order: the one added last runs first (outermost).
# CORS is outermost so that even 429 responses carry CORS headers.
app.add_middleware(RateLimitMiddleware, limit=RATE_LIMIT_PER_MINUTE, window=60.0)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # public, read-only data, no credentials
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["ETag", "X-Rules-Version", "Retry-After"],
)


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/app", include_in_schema=False)
def checker_page():
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html", headers=PAGE_HEADERS)


@app.get("/")
def root():
    return {
        "name": "FDP Metadata Rules API",
        "rules_version": DATA["version"],
        "license": "MIT",
        "links": {
            "rules": "/api/v1/rules",
            "layers": [f"/api/v1/rules/{layer}" for layer in LAYER_ORDER],
            "app": "/app",
            "validate": "/api/v1/validate",
            "version": "/api/v1/version",
            "health": "/api/v1/health",
            "openapi": "/openapi.json",
            "docs": "/docs",
        },
    }


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/version")
def version():
    return {
        "rules_version": DATA["version"],
        "status": DATA["status"],
        "sha256": SHA256,
        "layers": LAYER_ORDER,
        "field_count": count_fields(DATA),
    }


@app.get("/api/v1/rules")
def all_rules(include_proposed: bool = False):
    return prepare(DATA, include_proposed)


@app.get("/api/v1/rules/{layer}")
def layer_rules(layer: str, include_proposed: bool = False):
    layer_data = get_layer(DATA, layer)
    if layer_data is None:
        return not_found("layer not found", layer=layer, valid_layers=LAYER_ORDER)
    return prepare(layer_data, include_proposed)


@app.get("/api/v1/rules/{layer}/{field}")
def field_rule(layer: str, field: str, include_proposed: bool = False):
    if get_layer(DATA, layer) is None:
        return not_found("layer not found", layer=layer, valid_layers=LAYER_ORDER)
    rule = get_field(DATA, layer, field)
    if rule is None:
        return not_found("field not found", layer=layer, field=field)
    return prepare(rule, include_proposed)


class ValidateRequest(BaseModel):
    layer: str
    metadata: dict[str, Any] = Field(max_length=100)

    model_config = {
        "json_schema_extra": {
            "example": {
                "layer": "fdp",
                "metadata": {
                    "title": "EEPA FAIR Data Point",
                    "contact_point": "HDS@eepa.be",
                    "license": "https://opensource.org/license/MIT",
                    "language": "http://id.loc.gov/vocabulary/iso639-1/en",
                    "version": "1.1",
                },
            }
        }
    }


@app.post("/api/v1/validate")
def validate_endpoint(body: ValidateRequest, include_proposed: bool = False):
    """Check one metadata record (one layer) and list what is wrong. Nothing is stored."""
    if get_layer(DATA, body.layer) is None:
        return not_found("layer not found", layer=body.layer, valid_layers=LAYER_ORDER)
    too_long = [k for k, v in body.metadata.items() if len(str(v)) > MAX_VALUE_CHARS]
    if too_long:
        return JSONResponse(
            status_code=422,
            content={"error": "value too long", "fields": too_long, "max_chars": MAX_VALUE_CHARS},
        )
    return check_metadata(DATA, body.layer, body.metadata, include_proposed)
