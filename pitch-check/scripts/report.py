"""Pitch Check report layout.

Presentation only: never changes a level. Edit freely without touching the
rubric or score.py.

short (report.md, one for the whole run, what the user sees first): per pitch,
the level counts, flags that affect how to read it, and one row per dimension
with a short note. What the user can ask for next is said in SKILL.md, not here.
full ({pitch_id}.md, one per pitch, for follow-ups and printing):
adds the author's timeline, disclosure, full reasoning, what is missing, every
citation, and questions for the author.
"""
from config import DIMENSIONS, LEVELS, NAMES

EXCERPT_MAX = 200
NOT_CHECKED = {
    "unreadable": ("unreadable", "the file could not be read; check the extraction and resubmit."),
    "not_stock_pitch": ("out of scope", "not an investment pitch for a stock."),
    "short_selling": ("out of scope", "a short-selling pitch; the rubric is long-only."),
}
LEGEND = ("Levels: Missing (not in the pitch) · Mentioned (present, but asserted or generic) · "
          "Partial (specific, with a material gap) · Complete (meets the rubric's full test; "
          "worth researching, not proven).")
ORDER_NOTE = ("Ordered by number of Complete, then Partial, then Mentioned dimensions; = marks a tie. "
              "This is a count, not a verdict.")
SIZE_NOTE = "The rubric was built for micro and small caps (up to about $2B)."
FOOTER = ("Levels follow a custom rubric and use only the submitted pitch. They measure completeness, "
          "not investment merit. Claims were not verified.")


# --------------------------------------------------------------------------- helpers
def cell(text):
    """One line of text safe to drop into markdown. Pitch text is untrusted, so
    pipes, brackets, angle brackets and backticks are escaped (no links, images, HTML)."""
    out = " ".join(str(text or "").split())
    for ch in "|[]<>`":
        out = out.replace(ch, "\\" + ch)
    return out


def clip(text, n=EXCERPT_MAX):
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def dedupe(items):
    seen, out = set(), []
    for x in items:
        x = str(x or "").strip()
        if x and x.lower() not in seen:
            seen.add(x.lower())
            out.append(x)
    return out


def locators(dim):
    return dedupe(c.get("locator") for c in dim.get("citations") or [])


def summary(calc):
    """'4 Complete, 2 Partial, 1 Missing': counts from Complete down, zeros left out."""
    return ", ".join(f"{n} {LEVELS[lvl]}" for lvl, n in sorted(calc["counts"].items(), reverse=True) if n)


# --------------------------------------------------------------------------- facts and flags
def cap_line(d):
    """The market cap exactly as the pitch states it; nothing if it states none."""
    cap = d.get("stated_market_cap") if isinstance(d.get("stated_market_cap"), dict) else {}
    text = str(cap.get("text") or "").strip()
    return f"Market cap (as stated in the pitch): {cell(text)}." if cap.get("stated") is True and text else ""


def date_line(dates):
    if dates["flag"] == "missing":
        return "**Undated:** catalysts and prices may be out of date."
    if dates["flag"] == "future":
        return f"**Pitch date:** {dates['pitch_date']} is after the report date; check it."
    if dates["flag"] == "stale":
        return (f"**Stale:** dated {dates['pitch_date']} (about {dates['age_days'] // 30} months old); "
                "catalysts and prices may be out of date.")
    return f"Pitch date: {dates['pitch_date']}."


def exhibits_line(d):
    ex = dedupe(d.get("exhibits_unread") or [])
    return f"**Exhibits not read:** {cell('; '.join(ex))}. Levels credit only what could be read." if ex else ""


def timeline_line(d):
    tl = d.get("author_timeline") if isinstance(d.get("author_timeline"), dict) else {}
    horizon, target = str(tl.get("horizon") or "").strip(), str(tl.get("target_return") or "").strip()
    miles = [m for m in tl.get("milestones") or [] if isinstance(m, dict) and (m.get("what") or m.get("when"))]
    if not (horizon or target or miles):
        return "**Author's timeline:** not stated in the pitch."
    parts = [x for x in (f"horizon {horizon}" if horizon else "", f"target {target}" if target else "") if x]
    for m in miles[:3]:
        when, what = str(m.get("when") or "").strip(), str(m.get("what") or "").strip()
        parts.append(f"{when}: {what}" if when and what else (what or when))
    locs = dedupe(tl.get("locators") or [])
    return f"**Author's timeline:** {cell('; '.join(parts))}" + (f" ({cell('; '.join(locs))})" if locs else "") + "."


def disclosure_line(d):
    text = clip(d.get("disclosure"), 300)
    return f"**Disclosure:** {cell(text)}" if text else "**Disclosure:** none stated in the pitch."


# --------------------------------------------------------------------------- body
def level_table(d, detail):
    if detail:
        rows = ["| Dimension | Level | Reasoning | Missing | Where in pitch |", "|---|---|---|---|---|"]
    else:
        rows = ["| Dimension | Level | Note |", "|---|---|---|"]
    for k in DIMENSIONS:
        dim = d["scores"][k]
        level = LEVELS[dim["score"]]
        if detail:
            rows.append(f"| {NAMES[k]} | {level} | {cell(dim.get('rationale'))} | "
                        f"{cell(dim.get('missing_link'))} | {cell('; '.join(locators(dim))) or 'n/a'} |")
        else:
            note = clip(dim.get("short_reason") or dim.get("rationale") or "", 80)
            rows.append(f"| {NAMES[k]} | {level} | {cell(note)} |")
    return rows


def questions(d):
    out = []
    for i, g in enumerate(d["top_gaps"][:3], 1):
        out.append(f"{i}. **{NAMES[g['dimension']]}**: {cell(g['gap'])}  \n   Ask: {cell(g['analyst_question'])}")
    return ["**Questions for the author**", *out] if out else []


def citations(d):
    out = []
    for k in DIMENSIONS:
        seen, items = set(), []
        for c in d["scores"][k].get("citations") or []:
            key = (str(c.get("locator", "")).strip().lower(), str(c.get("excerpt", "")).strip().lower())
            if key not in seen:
                seen.add(key)
                items.append(f"\"{cell(c.get('excerpt'))}\""
                             + (f" ({cell(c['locator'])})" if c.get("locator") else ""))
        if items:
            out.append(f"- {NAMES[k]}: " + " · ".join(items))
    return ["**Citations**", *out] if out else []


# --------------------------------------------------------------------------- pitch / report
def render_pitch(r, detail):
    d, c = r["data"], r["calc"]
    if not c["checked"]:
        status, why = NOT_CHECKED[c["reason"]]
        out = [f"### {d['pitch_id']}: Not checked ({status})", f"Reason: {why}"]
    else:
        head = [f"**{summary(c)}**", date_line(r["dates"]), cap_line(d), exhibits_line(d)]
        if detail:
            head += [timeline_line(d), disclosure_line(d)]
        head = [h for h in head if h]
        out = [f"### {d['pitch_id']}", *[h + "  " for h in head[:-1]], head[-1], "", *level_table(d, detail)]
        if detail:
            for block in (citations(d), questions(d)):
                if block:
                    out.extend(["", *block])
            if d["readability"] != "good":
                out.extend(["", f"_Readability: {d['readability']}_"])
    if r["warnings"]:
        out.extend(["", *[f"- Warning: {cell(w)}" for w in dedupe(r["warnings"])]])
    return "\n".join(out)


def failed_block(failed):
    if not failed:
        return ""
    lines = ["**Could not score** (scorer output failed validation; rerun the scorer for these):"]
    lines += [f"- {cell(f['file'])}: {cell(clip(f['error'], 300))}" for f in failed]
    return "\n".join(lines)


def order_table(results):
    """Results arrive already ordered (score.order_key)."""
    rows = ["| Order | Pitch | Complete | Partial | Mentioned | Missing |", "|---|---|---|---|---|---|"]
    keys = [tuple(r["calc"]["counts"].values()) if r["calc"]["checked"] else None for r in results]
    for i, (r, k) in enumerate(zip(results, keys), 1):
        pid = r["data"]["pitch_id"]
        if k is None:
            status = NOT_CHECKED[r["calc"]["reason"]][0]
            rows.append(f"| – | {pid} | Not checked ({status}) | | | |")
            continue
        first = keys.index(k) + 1
        order = f"={first}" if keys.count(k) > 1 else str(i)
        n = r["calc"]["counts"]
        rows.append(f"| {order} | {pid} | {n[3]} | {n[2]} | {n[1]} | {n[0]} |")
    return rows


def render_report(results, today, failed=()):
    """Short report for the whole run. results must already be in batch order."""
    title = f"## Pitch Check · {today}"
    fb = failed_block(failed)
    if not results:
        return f"{title}\n\nNo pitches could be scored.\n\n{fb}\n"
    parts = [title]
    if len(results) > 1:
        parts.append("\n".join(order_table(results)) + f"\n\n_{ORDER_NOTE}_")
    if fb:
        parts.append(fb)
    body = "\n\n---\n\n".join(render_pitch(r, False) for r in results)
    return "\n\n".join(parts) + "\n\n" + body + f"\n\n---\n\n_{FOOTER}_\n"


def render_full(r, today):
    """Full report for one pitch."""
    title = f"## Pitch Check (full report): {r['data']['pitch_id']} · {today}"
    tail = "\n\n".join([LEGEND, SIZE_NOTE, FOOTER])
    return f"{title}\n\n{render_pitch(r, True)}\n\n---\n\n{tail}\n"
