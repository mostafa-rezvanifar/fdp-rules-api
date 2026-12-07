"use strict";

/* ---------- pure helpers (also unit-tested with node) ---------- */
const LAYER_NAMES = {
  fdp: "FDP (top level)", catalog: "Catalog (application)",
  dataset: "Dataset (user)", distribution: "Distribution (data)",
};
const MULTI = new Set(["keyword", "theme"]);
const LONG = new Set(["description", "keyword", "theme"]);
const BADGES = {
  leave_empty: "must stay empty", automatic: "set by the platform", date: "set by the platform",
  fixed_value: "fixed value", pattern: "format rule", free_text: "free text",
};
const PILLS = { PASS: "OK", FAIL: "Wrong", MISSING: "Missing", NOT_CHECKABLE: "Not checked" };
const EXAMPLE_TEXT = {
  description: "EEPA FDP publishes metadata for human trafficking and refugee research in the Horn of Africa " +
    "(covering March 2019 to now). Access level is restricted because the data is sensitive and personal. " +
    "For data queries, please contact the EEPA data steward at mailto:HDS@eepa.be.",
  title: "Human Trafficking Researchers",
  publisher: "European External Programme with Africa (EEPA)",
  common_data_model: "https://bioportal.bioontology.org/ontologies/HDS",
  keyword: "ransom\npost-conflict",
  theme: "https://hxlstandard.org/vocab/human-trafficking",
};

function badgeFor(rule) { return BADGES[rule.rule_type] || rule.rule_type; }

function hintFor(rule) {
  if (rule.rule_type === "fixed_value") return "Expected: " + rule.value;
  if (rule.rule_type === "pattern" && rule.example_valid) return "Example: " + rule.example_valid;
  if (MULTI.has(rule.id.split(".")[1])) return "One value per line.";
  return "";
}

function exampleFor(key, rule) {
  if (rule.rule_type === "fixed_value") return rule.value;
  if (rule.rule_type === "pattern" && rule.example_valid) return rule.example_valid;
  if (rule.rule_type === "free_text" || rule.rule_type === "pattern") return EXAMPLE_TEXT[key] || "";
  return "";
}

function brokenExample(key, validValue) {
  const broken = {
    contact_point: "someone@example.org",
    language: "https://id.loc.gov/vocabulary/iso639-1/en.html",
    version: "1",
  };
  return Object.prototype.hasOwnProperty.call(broken, key) ? broken[key] : validValue;
}

/* rows: [{key, value}] from the form -> metadata object (empty values left out) */
function buildMetadata(rows) {
  const metadata = {};
  for (const row of rows) {
    const text = String(row.value || "").trim();
    if (text === "") continue;
    metadata[row.key] = MULTI.has(row.key)
      ? text.split(/\r?\n/).map((s) => s.trim()).filter(Boolean)
      : text;
  }
  return metadata;
}

function curlCommand(origin, layer, metadata, includeProposed) {
  const url = origin + "/api/v1/validate" + (includeProposed ? "?include_proposed=true" : "");
  const body = JSON.stringify({ layer: layer, metadata: metadata });
  return "curl -s -X POST " + url + " \\\n  -H \"Content-Type: application/json\" \\\n  -d '" +
    body.replace(/'/g, "'\\''") + "'";
}

function summarize(response) {
  const s = response.summary;
  if (response.valid) return { ok: true, text: "No errors found" };
  const n = s.FAIL;
  return { ok: false, text: n + (n === 1 ? " field is wrong" : " fields are wrong") };
}

if (typeof module !== "undefined") {
  module.exports = { badgeFor, hintFor, exampleFor, brokenExample, buildMetadata, curlCommand, summarize, MULTI, LONG, LAYER_NAMES };
}

/* ---------- page (runs only in a browser) ---------- */
if (typeof document !== "undefined") {
  const state = { layer: "fdp", rules: null, fields: [] };
  const $ = (id) => document.getElementById(id);

  function el(tag, props, children) {
    const node = document.createElement(tag);
    Object.assign(node, props || {});
    for (const child of children || []) node.appendChild(child);
    return node;
  }

  async function getJson(url, options) {
    const response = await fetch(url, options);
    const body = await response.json();
    if (!response.ok && !body.error) throw new Error("Server answered " + response.status);
    return { status: response.status, body: body };
  }

  function showError(message) {
    const box = $("error");
    box.textContent = message;
    box.hidden = !message;
  }

  function renderForm(layerData) {
    const form = $("fields");
    form.textContent = "";
    state.fields = [];
    for (const [key, rule] of Object.entries(layerData.fields)) {
      const id = "f-" + key;
      const input = LONG.has(key)
        ? el("textarea", { id: id, name: key, rows: 3 })
        : el("input", { id: id, name: key, type: "text", autocomplete: "off" });
      const label = el("label", { htmlFor: id }, [
        document.createTextNode(rule.label),
        el("span", { className: "badge", textContent: badgeFor(rule) }),
      ]);
      const left = el("div", {}, [label, el("p", { className: "rule", textContent: rule.instruction })]);
      const hint = hintFor(rule);
      const right = el("div", {}, [input]);
      if (hint) right.appendChild(el("p", { className: "hint", textContent: hint }));
      const result = el("div", { className: "result", id: "r-" + key });
      right.appendChild(result);
      const row = el("div", { className: "field", id: "row-" + key }, [left, right]);
      form.appendChild(row);
      state.fields.push({ key: key, rule: rule, input: input, row: row, result: result });
    }
    clearResults();
  }

  function clearResults() {
    $("results").hidden = true;
    $("summary").textContent = "";
    $("warnings").textContent = "";
    for (const f of state.fields) { f.result.textContent = ""; f.row.className = "field"; }
  }

  function collect() {
    return buildMetadata(state.fields.map((f) => ({ key: f.key, value: f.input.value })));
  }

  function updateCurl() {
    $("curl").textContent = curlCommand(location.origin, state.layer, collect(), $("proposed").checked);
  }

  function fillExamples(broken) {
    for (const f of state.fields) {
      const value = exampleFor(f.key, f.rule);
      f.input.value = broken ? brokenExample(f.key, value) : value;
    }
    clearResults();
    updateCurl();
  }

  function renderResults(response) {
    const byField = {};
    for (const item of response.results) byField[item.field] = item;
    for (const f of state.fields) {
      const item = byField[f.key];
      f.result.textContent = "";
      f.row.className = "field" + (item ? " " + item.status : "");
      if (!item) continue;
      f.result.appendChild(el("span", { className: "pill " + item.status, textContent: PILLS[item.status] }));
      f.result.appendChild(document.createTextNode(item.reason));
      if (item.status === "FAIL" || item.status === "MISSING") {
        const fix = el("p", { className: "fix" });
        fix.appendChild(document.createTextNode("How to fix: " + item.instruction));
        if (item.example_valid) {
          fix.appendChild(document.createTextNode(" Example: "));
          fix.appendChild(el("code", { textContent: item.example_valid }));
        }
        f.result.appendChild(fix);
      }
    }
    const info = summarize(response);
    const summary = $("summary");
    summary.className = info.ok ? "ok" : "bad";
    summary.textContent = info.text;
    const s = response.summary;
    summary.appendChild(el("span", { className: "counts",
      textContent: s.PASS + " OK, " + s.FAIL + " wrong, " + s.MISSING + " missing, " + s.NOT_CHECKABLE + " not checked" }));
    const warnings = $("warnings");
    warnings.textContent = "";
    for (const w of response.warnings || []) {
      warnings.appendChild(el("li", { textContent: w.field + ": " + w.warning }));
    }
    $("results").hidden = false;
    $("results").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function check() {
    showError("");
    const metadata = collect();
    const suffix = $("proposed").checked ? "?include_proposed=true" : "";
    $("check").disabled = true;
    try {
      const { status, body } = await getJson("/api/v1/validate" + suffix, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ layer: state.layer, metadata: metadata }),
      });
      if (status === 429) { showError("Too many requests. Please wait a minute and try again."); return; }
      if (status !== 200) { showError(body.error || "The server could not check this record."); return; }
      renderResults(body);
    } catch (err) {
      showError("Could not reach the server. If it was idle, wait about a minute and try again.");
    } finally {
      $("check").disabled = false;
    }
  }

  async function loadLayer(layer) {
    state.layer = layer;
    for (const button of document.querySelectorAll(".tabs button")) {
      button.setAttribute("aria-pressed", String(button.dataset.layer === layer));
    }
    showError("");
    try {
      const { status, body } = await getJson("/api/v1/rules/" + layer);
      if (status !== 200) { showError(body.error || "Could not load the rules."); return; }
      $("layer-note").textContent = body.title + " - " + body.description;
      renderForm(body);
      updateCurl();
    } catch (err) {
      showError("Could not load the rules. If the server was idle, wait about a minute and reload.");
    }
  }

  async function init() {
    const tabs = $("tabs");
    for (const [layer, name] of Object.entries(LAYER_NAMES)) {
      const button = el("button", { type: "button", textContent: name });
      button.dataset.layer = layer;
      button.setAttribute("aria-pressed", "false");
      button.addEventListener("click", () => loadLayer(layer));
      tabs.appendChild(button);
    }
    $("check").addEventListener("click", check);
    $("example-ok").addEventListener("click", () => fillExamples(false));
    $("example-bad").addEventListener("click", () => fillExamples(true));
    $("clear").addEventListener("click", () => { for (const f of state.fields) f.input.value = ""; clearResults(); updateCurl(); });
    $("proposed").addEventListener("change", updateCurl);
    $("fields").addEventListener("input", updateCurl);
    await loadLayer("fdp");
    try {
      const { body } = await getJson("/api/v1/version");
      $("version").textContent = "Rules version " + body.rules_version + " (sha256 " + body.sha256.slice(0, 12) + "...)";
    } catch (err) { /* footer only */ }
  }

  init();
}
