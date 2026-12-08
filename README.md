# FDP Metadata Rules API and Checker

A small central service that

1. **publishes the metadata rules** of the FAIR Data Point (FDP) instruction manual, for all four FDP layers, in a machine-readable form, and
2. **checks a metadata record** against those rules and tells the author which fields are right and which must be corrected.

Applications and people use the same rules, so the instruction manual stays the single standard.

- Live service: <https://fdp-rules-api.onrender.com>
- Web page for people: <https://fdp-rules-api.onrender.com/app>
- Interactive API documentation: <https://fdp-rules-api.onrender.com/docs>

> The free hosting plan puts the service to sleep when it is idle. The first request after a pause can take up to a minute.

## The four layers

| Key | Layer | Describes |
|---|---|---|
| `fdp` | FAIR Data Point | the top-level / entry point (17 fields) |
| `catalog` | Catalog | one application (11 fields) |
| `dataset` | Dataset | one user of the application (15 fields) |
| `distribution` | Distribution | the data itself (17 fields) |

In total there are **60 rules**, taken from the instruction manual "Configuring the metadata of your FDP".

## For people: the web page

Open `/app`, then

1. choose the layer,
2. fill in the fields (every field shows its rule and an example),
3. press **Check my metadata**.

Every field is marked **OK**, **Wrong** (with the reason, the rule and a correct example), **Missing** or **Not checked**. Two buttons load a correct example and an example with errors. Nothing you type is stored.

## For applications: the API

Base URL `https://fdp-rules-api.onrender.com`. All answers are JSON.

| Method and path | Returns |
|---|---|
| `GET /api/v1/rules` | all rules of all layers |
| `GET /api/v1/rules/{layer}` | the rules of one layer |
| `GET /api/v1/rules/{layer}/{field}` | the rule of one field, e.g. `/api/v1/rules/fdp/contact_point` |
| `POST /api/v1/validate` | checks one record of one layer (see below) |
| `GET /api/v1/version` | rules version, sha256 of the rules file, number of fields |
| `GET /api/v1/health` | `{"status": "ok"}` |

Every answer carries the headers `X-Rules-Version` and `ETag` (hash of the rules file), so an application can tell exactly which rules it used.

### Fetch the rules of a layer

```bash
curl -s https://fdp-rules-api.onrender.com/api/v1/rules/catalog
```

### Check a record

```bash
curl -s -X POST https://fdp-rules-api.onrender.com/api/v1/validate \
  -H "Content-Type: application/json" \
  -d '{"layer": "fdp", "metadata": {"contact_point": "HDS@eepa.be", "license": "https://opensource.org/license/MIT"}}'
```

Field names are the keys of the rules (`contact_point`); the labels of the manual (`Contact point`) are accepted too. Keywords and themes can be sent as a list. The answer contains

- `valid`: `false` as soon as one field is wrong,
- `summary`: how many fields are `PASS`, `FAIL`, `MISSING`, `NOT_CHECKABLE`,
- `results`: one entry per field, with the reason and, for wrong or missing fields, the rule text and a correct example,
- `unknown_fields`: names that are not in the rules, with a suggestion ("did you mean ...").

| Status | Meaning |
|---|---|
| `PASS` | follows the rule |
| `FAIL` | breaks the rule (for example a field that must stay empty has a value) |
| `MISSING` | a value is required but none was given |
| `NOT_CHECKABLE` | the manual gives no machine-checkable constraint (free text) or the platform fills the field itself |

`POST /api/v1/validate?include_proposed=true` additionally returns **warnings** from proposed constraints (see Limitations).

### Limits

At most 60 requests per minute per IP address (`429` with a `Retry-After` header afterwards). CORS allows `GET` and `POST` from any origin. A value can be at most 20,000 characters.

## How the rules are defined

All rules live in one file, `data/rules.json`, separate from the code. Every rule has a stable id (`fdp.contact_point`), the text of the manual, a type and, where useful, a pattern and examples.

| Rule type | Meaning |
|---|---|
| `leave_empty` | must stay empty |
| `fixed_value` | must equal a given value (some only when another field is filled, e.g. Format when Access URL is filled) |
| `pattern` | must match a regular expression (e.g. `mailto:` contact point, version `A.B`) |
| `date` | a date (set by the platform) |
| `automatic` | filled by the platform |
| `free_text` | free text, not machine-checkable |
| `undefined` | shown by the platform but not defined in the manual |

Each rule has a `source`: `manual` (stated in the instruction manual) or `my_proposal` (proposed, not yet approved).

## Check a live FAIR Data Point

`scripts/check_fdp.py` reads the RDF of a running FDP, maps it to the rule keys and checks every layer through the API. It needs `pip install rdflib`.

```bash
python scripts/check_fdp.py https://fairdp.eepa.be/ --depth 3 --limit 1
python scripts/check_fdp.py <catalog-url> --layer catalog --depth 2
python scripts/check_fdp.py <url> --local      # use the code in this repository instead of the live API
```

The script runs on your own computer. The public server deliberately does not fetch addresses for you, because a service that downloads any URL it is given can be abused to reach other networks.

## Run it yourself

The easiest way, on any computer with Docker (no Python needed):

```bash
git clone https://github.com/mostafa-rezvanifar/fdp-rules-api.git
cd fdp-rules-api
docker compose up --build -d      # then open http://localhost:8000/app
```

The complete guide from zero to finished (installing Docker on Windows, macOS and Linux, using the service, updating, troubleshooting) is in **[docs/INSTALL.md](docs/INSTALL.md)**.

Without Docker:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://127.0.0.1:8000/app
python -m pytest -q                    # tests
```

`requirements.txt` is the exact set of versions the service was tested with (it also contains the test tools).

### Deployment (Render, free plan)

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"` |
| Environment | `PYTHON_VERSION=3.14.4` (optional: `RATE_LIMIT_PER_MINUTE`, default 60) |
| Health check path | `/api/v1/health` |

Render deploys again after every push to `main`.

## Project layout

```
app/main.py         web server and endpoints
app/rules.py        reads rules.json
app/validator.py    checks one value against one rule
app/checker.py      checks a whole record of one layer
app/rdf_mapping.py  maps RDF predicates of an FDP to rule keys
app/limiter.py      rate limiter
app/security.py     rate-limit middleware
app/static/         the web page (HTML, CSS, JavaScript)
Dockerfile, docker-compose.yml, .dockerignore   run it in a container
docs/INSTALL.md     installation and use guide, from zero to finished
data/rules.json     the 60 rules
scripts/check_fdp.py  checks a live FDP
tests/              automated tests
```

## Changing a rule

1. Edit `data/rules.json` (and raise `version`).
2. Run `python -m pytest -q`.
3. Push to `main`. After the automatic deploy, `/api/v1/version` shows the new version and hash.

## Limitations and decisions

- **The manual is the standard.** Nothing is invented: rules the manual does not define are marked `NOT_CHECKABLE` or `undefined` and are for human review.
- **Proposed constraints** (for example a description of 250 to 500 characters, with a first sentence of at most 150 characters, because platform cards cut text at about 180 characters) are marked `my_proposal`, are **not** part of the default answers and appear only as warnings with `include_proposed=true`, until the manual's author approves them.
- **Free text** such as titles and descriptions cannot be judged by a program; they need human review.
- **The service does not reject anything by itself.** It reports what breaks the rules; applications and FDP administrators decide what to do.
- **Nothing is stored.** The service keeps no records of what is checked.

## License

MIT, see [LICENSE](LICENSE).
