#!/usr/bin/env python3
"""Pitch Check report builder.

Takes one or more scorer JSON files, validates them, counts levels, runs the
date check, and prints the short markdown report laid out by
report.py. With --out it also saves a full report per pitch and the data for
follow-up questions.

There is no overall grade: the script only counts and orders, so results are
repeatable and the user decides what the levels mean for them.

Usage:
  score.py result.json [result2.json ...] [--out RUN_DIR] [--date YYYY-MM-DD]

Invalid input files do not stop the run: valid pitches are reported, failures
are listed under "Could not score", and the exit code is 1.
"""
import argparse
import json
import os
import re
import shlex
import sys
from datetime import date

from config import DIMENSIONS, NAMES, STALE_DAYS
import report


def is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# --------------------------------------------------------------------------- validation
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "output_schema.json")
TYPES = {"string": lambda v: isinstance(v, str), "boolean": lambda v: isinstance(v, bool),
         "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
         "number": is_number, "null": lambda v: v is None,
         "object": lambda v: isinstance(v, dict), "array": lambda v: isinstance(v, list)}


def check_schema(value, node, root, path, errors, warnings):
    """Check value against the subset of JSON Schema that output_schema.json uses.
    Extra properties and over-long lists are warnings; everything else is an error."""
    if "$ref" in node:
        node = root["$defs"][node["$ref"].rsplit("/", 1)[-1]]
    types = node.get("type")
    if types:
        types = [types] if isinstance(types, str) else types
        if not any(TYPES[t](value) for t in types):
            errors.append(f"{path} must be {' or '.join(types)}")
            return
    if "enum" in node and value not in node["enum"]:
        errors.append(f"{path} must be one of {', '.join(map(str, node['enum']))}")
        return
    if is_number(value):
        if value < node.get("minimum", value) or value > node.get("maximum", value):
            errors.append(f"{path} is out of range")
    if isinstance(value, dict):
        props = node.get("properties", {})
        for k in node.get("required", []):
            if k not in value:
                errors.append(f"{path}.{k} is missing")
        for k, v in value.items():
            if k in props:
                check_schema(v, props[k], root, f"{path}.{k}", errors, warnings)
            elif node.get("additionalProperties") is False:
                warnings.append(f"{path}.{k} is not in the schema; ignored")
    if isinstance(value, list):
        if len(value) > node.get("maxItems", len(value)):
            warnings.append(f"{path} has more than {node['maxItems']} items; showing the first {node['maxItems']}")
        for i, v in enumerate(value):
            check_schema(v, node.get("items", {}), root, f"{path}[{i}]", errors, warnings)


ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def validate(data, schema=None):
    """Return (errors, warnings). Errors make the result unusable.
    The schema sets the shape; the rules below are ones it cannot express."""
    schema = schema or load_schema()
    errors, warnings = [], []
    check_schema(data, schema, schema, "output", errors, warnings)
    if errors:
        return errors, warnings
    if not ID_RE.fullmatch(data["pitch_id"]):
        errors.append("pitch_id must be letters, digits, '.', '_' or '-' (it names files), and start with a letter or digit")
    elif data["pitch_id"].lower() in ("report", "report.json", "results"):
        errors.append("pitch_id must not be 'report', 'report.json' or 'results' (it would clash with run files)")

    checked = data["is_stock_pitch"] is True and data["readability"] != "unreadable"
    if not checked:
        return errors, warnings
    no_short = []
    for k in DIMENSIONS:
        d, name = data["scores"][k], NAMES[k]
        s, cites = d["score"], d["citations"]
        if s is None:
            errors.append(f"{name}: no level given")
            continue
        if not d["rationale"].strip():
            errors.append(f"{name}: no rationale")
        if s > 0 and not cites:
            errors.append(f"{name}: rated above Missing without a citation from the pitch")
        if s > 0 and any(not c["excerpt"].strip() for c in cites):
            errors.append(f"{name}: a citation has an empty excerpt")
        if s < 3 and not d["missing_link"].strip():
            errors.append(f"{name}: rated below Complete without saying what is missing")
        if s == 0 and cites:
            warnings.append(f"{name}: rated Missing but citations were listed")
        if not d["short_reason"].strip():
            no_short.append(name)
    if no_short:
        warnings.append("no short reason for " + ", ".join(no_short)
                        + "; the report shows the longer rationale instead")
    return errors, warnings


_SCHEMA = None


def load_schema():
    global _SCHEMA
    if _SCHEMA is None:
        with open(SCHEMA_PATH, encoding="utf-8") as f:
            _SCHEMA = json.load(f)
    return _SCHEMA


# --------------------------------------------------------------------------- pitch date
def assess_date(data, today):
    """Staleness of the pitch's own publication date relative to the report date."""
    raw = str(data.get("pitch_date") or "").strip()
    out = {"pitch_date": None, "age_days": None, "flag": "missing", "warnings": []}
    if not raw:
        return out
    try:
        d = date.fromisoformat(raw)
    except ValueError:
        out["warnings"].append(f"pitch_date {raw!r} is not YYYY-MM-DD; treated as not stated")
        return out
    age = (date.fromisoformat(today) - d).days
    out.update(pitch_date=raw, age_days=age,
               flag="future" if age < 0 else "stale" if age > STALE_DAYS else "ok")
    return out


# --------------------------------------------------------------------------- levels
NOT_CHECKED = {"unreadable", "not_stock_pitch", "short_selling"}


def assess(data):
    """Whether the pitch was checked, its levels, and level counts. No grade."""
    if data["readability"] == "unreadable":
        reason = "unreadable"
    elif data["is_stock_pitch"] is not True:
        reason = "not_stock_pitch"
    elif data["direction"] == "short":
        reason = "short_selling"
    else:
        reason = None
    if reason:
        return {"checked": False, "reason": reason, "levels": None, "counts": None}
    s = {k: data["scores"][k]["score"] for k in DIMENSIONS}
    return {"checked": True, "reason": None, "levels": s,
            "counts": {lvl: sum(1 for v in s.values() if v == lvl) for lvl in (3, 2, 1, 0)}}


def order_key(r):
    """Batch order: most Complete, then most Partial, then most Mentioned. Not-checked last."""
    c = r["calc"]["counts"]
    return (1, 0, 0, 0) if c is None else (0, -c[3], -c[2], -c[1])


# --------------------------------------------------------------------------- CLI
def load(paths):
    """Return (loaded [(path, data, warnings)], failed [{file, error}])."""
    loaded, failed = [], []
    for path in paths:
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            failed.append({"file": path, "error": f"cannot read JSON ({e})"})
            continue
        if not isinstance(data, dict):
            failed.append({"file": path, "error": "not a JSON object"})
            continue
        errors, warnings = validate(data)
        if errors:
            failed.append({"file": path, "error": "; ".join(errors)})
            continue
        loaded.append((path, data, warnings))

    by_id = {}
    for path, data, _ in loaded:
        by_id.setdefault(data["pitch_id"], []).append(path)
    dupes = {i: ps for i, ps in by_id.items() if len(ps) > 1}
    for i, ps in dupes.items():
        for path in ps:
            failed.append({"file": path, "error": f"duplicate pitch_id {i!r} (in {', '.join(ps)})"})
    return [x for x in loaded if x[1]["pitch_id"] not in dupes], failed


def run(argv=None):
    """Parse args, score, write outputs. Returns (results, failed, markdown)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--date", default=None, help="report date, YYYY-MM-DD (default today)")
    ap.add_argument("--out", help="run folder: writes report.md, report.json and {pitch_id}.md (full report per pitch) there")
    argv = sys.argv[1:] if argv is None else list(argv)
    args = ap.parse_args(argv)
    today = args.date or date.today().isoformat()

    loaded, failed = load(args.inputs)
    results = []
    for path, data, warnings in loaded:
        try:
            dates = assess_date(data, today)
            r = {"data": data, "dates": dates, "calc": assess(data),
                 "warnings": warnings + dates["warnings"]}
            for detail in (True, False):  # dry-run every report path
                report.render_pitch(r, detail)
        except Exception as e:  # one bad file must never sink the batch
            failed.append({"file": path, "error": f"unexpected error while scoring ({type(e).__name__}: {e})"})
            continue
        results.append(r)

    results.sort(key=order_key)
    md = report.render_report(results, today, failed=failed)
    if args.out:
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as f:
            f.write(md)
        for r in results:
            with open(os.path.join(args.out, r["data"]["pitch_id"] + ".md"), "w", encoding="utf-8") as f:
                f.write(report.render_full(r, today))
    print(md)

    if args.out:
        payload = {
            "status": "partial" if failed else "ok",
            "report_date": today,
            "command": shlex.join([sys.executable or "python3", os.path.abspath(__file__), *argv]),
            "results": [{
                "pitch_id": r["data"]["pitch_id"],
                "checked": r["calc"]["checked"],
                "not_checked_reason": r["calc"]["reason"],
                "summary": report.summary(r["calc"]) if r["calc"]["checked"] else None,
                "levels": None if not r["calc"]["checked"] else
                          {k: report.LEVELS[v] for k, v in r["calc"]["levels"].items()},
                "counts": None if not r["calc"]["checked"] else
                          {report.LEVELS[k]: v for k, v in r["calc"]["counts"].items()},
                "pitch_date": r["dates"]["pitch_date"],
                "pitch_date_flag": r["dates"]["flag"],
                "pitch_age_days": r["dates"]["age_days"],
                "evaluator": r["data"],
                "warnings": r["warnings"],
            } for r in results],
            "failed": failed,
        }
        with open(os.path.join(args.out, "report.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    return results, failed, md


def main():
    _, failed, _ = run()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
