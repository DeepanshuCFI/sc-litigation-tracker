#!/usr/bin/env python3
"""High Court watch: a weekly web check on what Indian Kanoon does not carry.

Indian Kanoon carries the order sheets of some High Courts (Chhattisgarh) and
not of others (the Rajasthan suo motu matter has none). For a tracked High
Court case marked `"web_watch": true` in curation.json, and for new suo motu
road-safety matters in any High Court, this step searches the web and writes
what it finds to data/hc_watch.json.

That file is a review queue. Nothing in it reaches the page. A person reads the
sources, and what holds up is added to curation.json by hand (`manual_orders`
with a link, `order_notes`, a new case). The tracker's rule is that every line
on the page is grounded in an order someone has read, and a web search result
is not that.

Runs on whichever backend LLM_BACKEND names (see auto_curate.ask). On the API
it is priced against the same monthly cap as the rest of the curation.

Usage: python3 pipeline/hc_watch.py [--no-discovery]
"""

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_curate as ac
import llm_api
from build_registry import is_supreme_court

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "hc_watch.json"

# How far one check may look: web searches, and pages opened. The first live run
# (22 Dec 2026) stopped early at 6 and 4. On the API these larger limits apply
# once its prompt cache is seen working, which keeps the cost of the extra
# reading down (llm_api.research); until then that backend stays at 6 and 4.
MAX_SEARCHES = int(os.environ.get("HC_WATCH_MAX_SEARCHES", "12"))
MAX_FETCHES = int(os.environ.get("HC_WATCH_MAX_FETCHES", "8"))

SYSTEM = (
    "You check Indian court news for Crashfree India's road-safety litigation tracker. Report only "
    "what a source you opened actually states, and give the URL for every item. Prefer, in this "
    "order: the High Court's own order or website; a law reporter that reproduces or quotes the "
    "order (LiveLaw, Bar and Bench, Verdictum, Law Beat); a national newspaper. Give dates as "
    "YYYY-MM-DD and only when the source states them; never work a date out. If you find nothing "
    "new, return an empty list. Do not fill a gap with what probably happened. Write plain, short "
    "sentences."
)

CASE_SCHEMA = {
    "type": "object",
    "properties": {
        "updates": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "date": {"type": "string"},
                    "what_happened": {"type": "string"},
                    "next_date": {"type": "string"},
                    "source_kind": {"type": "string",
                                    "enum": ["court order", "court website", "law reporter", "press"]},
                    "source_urls": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["date", "what_happened", "next_date", "source_kind", "source_urls"],
                "additionalProperties": False,
            },
        },
        "note": {"type": "string"},
    },
    "required": ["updates", "note"],
    "additionalProperties": False,
}

DISCOVERY_SCHEMA = {
    "type": "object",
    "properties": {
        "matters": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "court": {"type": "string"},
                    "title": {"type": "string"},
                    "case_number": {"type": "string"},
                    "started": {"type": "string"},
                    "what_it_is_about": {"type": "string"},
                    "latest": {"type": "string"},
                    "source_urls": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["court", "title", "case_number", "started", "what_it_is_about",
                             "latest", "source_urls"],
                "additionalProperties": False,
            },
        },
        "note": {"type": "string"},
    },
    "required": ["matters", "note"],
    "additionalProperties": False,
}


def case_prompt(spec: dict, latest_order: str) -> str:
    return (
        f"Case: {spec['title']}\nCourt: {spec.get('court')}\n"
        f"Case number as we have it: {spec.get('case_number')}\n"
        f"Latest order we hold: {latest_order or 'none'}\n"
        f"Where it stood: {spec.get('latest_development', '')}\n\n"
        f"Find every hearing or order in this case AFTER {latest_order or 'it began'}: the date, "
        f"what the Court ordered or recorded, and the next date if one was fixed. One entry per "
        f"hearing date, oldest first.")


def discovery_prompt(known: list, since: str) -> str:
    return (
        "Find High Court matters in India that a High Court took up on its own motion (suo motu) "
        f"about road safety or road deaths, with a hearing or order since {since}. Leave out "
        "individual accident-compensation cases and matters that are only about one crash with no "
        "wider directions. We already track these, so leave them out too:\n- "
        + "\n- ".join(known) + "\n\nAt most six matters, the most significant first.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-discovery", action="store_true",
                    help="check tracked cases only; skip the sweep for new matters")
    args = ap.parse_args()

    curation = json.loads(ac.CURATION_PATH.read_text())
    registry = json.loads((ROOT / "data" / "cases.json").read_text())
    latest = {c["id"]: c.get("latest_order") for c in registry["cases"]}
    hc = [s for s in curation["tracked_cases"] if not is_supreme_court(s.get("court"))]
    watched = [s for s in hc if s.get("web_watch")]

    previous = json.loads(OUT_PATH.read_text()) if OUT_PATH.exists() else {}
    seen = set(previous.get("seen", []))
    out = {"checked": date.today().isoformat(), "cases": [], "new_matters": [], "errors": [],
           "how_to_use": "Review queue only. Read each source; add what holds up to "
                         "pipeline/curation.json by hand. Nothing here is published."}

    for spec in watched:
        if ac.LLM_DOWN["reason"]:
            break
        try:
            res = ac.research(SYSTEM, case_prompt(spec, latest.get(spec["id"])), CASE_SCHEMA,
                              MAX_SEARCHES, MAX_FETCHES)
            updates = []
            for u in res.get("updates", []):
                key = f"{spec['id']}|{u.get('date')}"
                updates.append({**u, "first_reported": key not in seen})
                seen.add(key)
            out["cases"].append({"case": spec["id"], "title": spec["title"],
                                 "latest_order_on_record": latest.get(spec["id"]),
                                 "updates": updates, "note": res.get("note", "")})
        except ac.LLMUnavailable as e:
            out["errors"].append(f"{spec['id']}: {e}")
        except Exception as e:
            out["errors"].append(f"{spec['id']}: {e}")

    if not args.no_discovery and not ac.LLM_DOWN["reason"]:
        try:
            since = date.today().replace(day=1).isoformat()   # this month; the sweep runs weekly
            known = [f"{s['title']} ({s.get('court')})" for s in hc]
            res = ac.research(SYSTEM, discovery_prompt(known, since), DISCOVERY_SCHEMA,
                              MAX_SEARCHES, MAX_FETCHES)
            for m in res.get("matters", []):
                key = f"new|{m.get('court')}|{m.get('case_number') or m.get('title')}"
                out["new_matters"].append({**m, "first_reported": key not in seen})
                seen.add(key)
            out["discovery_note"] = res.get("note", "")
        except Exception as e:
            out["errors"].append(f"discovery: {e}")

    out["seen"] = sorted(seen)
    out["llm_backend"] = ac.backend() if not ac.LLM_DOWN["reason"] else "unavailable"
    if ac.LLM_DOWN["reason"]:
        out["llm_unavailable"] = ac.LLM_DOWN["reason"]
    if out["llm_backend"] == "api":
        out["api_spend"] = llm_api.run_summary()
    OUT_PATH.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    fresh = sum(u["first_reported"] for c in out["cases"] for u in c["updates"])
    print(f"High Court watch: {len(watched)} case(s) checked, {fresh} update(s) not seen before, "
          f"{sum(m['first_reported'] for m in out['new_matters'])} new matter(s), "
          f"{len(out['errors'])} error(s). Review queue: data/hc_watch.json")


if __name__ == "__main__":
    main()
