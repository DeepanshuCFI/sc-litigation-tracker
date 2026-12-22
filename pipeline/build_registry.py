#!/usr/bin/env python3
"""Build data/cases.json from raw search hits + curation.json.

Assignment: normalized doc title matched against each tracked case's `match`
substrings, within the case's own court (see doc_matches). Same-date duplicates within a case (judgment + daily-order copies)
collapse to one timeline entry, preferring the judgments doctype.
Unassigned docs are written to data/raw/_unassigned.json for audit.
"""

import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CURATION = json.loads((ROOT / "pipeline" / "curation.json").read_text())


def norm_title(t: str) -> str:
    t = re.sub(r"<[^>]+>", "", t or "")
    t = re.sub(r"\s+on\s+\d{1,2}\s+\w+,\s+\d{4}\s*$", "", t)
    t = re.sub(r"[&.,]", "", t).lower()
    t = re.sub(r"\s+(and|ors|anr|etc|others)\b", "", t)
    return re.sub(r"\s+", " ", t).strip()


SUPREME_COURT = "Supreme Court of India"


def is_supreme_court(court: str) -> bool:
    """A case with no `court` is a Supreme Court case: that was the only court
    the tracker followed until the High Court demo (22 Dec 2026)."""
    return "supreme court" in (court or SUPREME_COURT).lower()


def doc_matches(spec: dict, d: dict) -> bool:
    """Does this raw Indian Kanoon document belong to this tracked case?

    Title pattern and date window, as before, plus two checks added with the
    High Courts:

    match_source  the court the document must come from, as Indian Kanoon names
                  it in `docsource` ("Chattisgarh High Court", their spelling).
                  Without it the case is a Supreme Court case and takes Supreme
                  Court documents only, so a High Court order with a look-alike
                  title can never land on a Supreme Court timeline.
    match_query   text that must appear in one of the queries that found the
                  document. High Courts title every suo motu PIL the same way
                  ("In The Matter Of Suo Moto Public Interest ... vs State Of
                  Chhattisgarh"), so the title cannot tell two of them apart;
                  the case number in the seed query can.
    """
    if not any(m and m in norm_title(d.get("title")) for m in spec.get("match", [])):
        return False
    if not (spec.get("date_min", "0000") <= (d.get("publishdate") or "?") <= spec.get("date_max", "9999")):
        return False
    source = (d.get("docsource") or "").lower()
    want = (spec.get("match_source") or "supreme court").lower()
    if source and want not in source:
        return False
    q = (spec.get("match_query") or "").lower()
    if q and not any(q in (x or "").lower() for x in d.get("queries", [])):
        return False
    return True


def collapse_by_date(hits: list) -> dict:
    """One timeline entry per date. When a judgment and its daily-order copy share
    a date, keep the judgment (docsource without 'Daily Order'). The old sort was
    alphabetical on docsource, which put 'Supreme Court - Daily Orders' first and
    so kept the bare order instead."""
    by_date: dict = {}
    for d in sorted(hits, key=lambda x: "Daily Order" in (x.get("docsource") or "")):
        dt = d.get("publishdate") or "?"
        if dt not in by_date:
            by_date[dt] = d
    return by_date


def build_timeline(spec: dict, by_date: dict, existing: dict) -> list:
    """A case's orders, oldest first: Indian Kanoon's documents plus any order
    added by hand from the court's own site or another named copy
    (`manual_orders` in curation.json: date, link, source). Indian Kanoon publishes some orders days
    after the Court uploads them; the hand-added entry fills that gap and gives
    way to the Indian Kanoon document for the same date once it arrives, so the
    order count does not change and the hand-written summary is kept."""
    notes = spec.get("order_notes", {})
    manual = {m["date"]: m for m in spec.get("manual_orders", [])}
    orders = []
    for dt in sorted(set(by_date) | set(manual)):
        prev = existing.get((spec["id"], dt), {})
        note = notes.get(dt, {})
        if dt in by_date:
            tid = by_date[dt]["tid"]
            order = {"date": dt, "tid": tid, "link": f"https://indiankanoon.org/doc/{tid}/"}
        else:
            order = {"date": dt, "tid": None, "link": manual[dt]["link"], "manual": True,
                     "source": manual[dt].get("source", spec.get("court", SUPREME_COURT))}
        order["gist"] = note.get("gist") or prev.get("gist", "")
        order["significance"] = note.get("significance") or prev.get("significance", "routine")
        orders.append(order)
    return orders


def clean(t: str) -> str:
    return re.sub(r"<[^>]+>", "", t or "")


def main() -> None:
    index = json.loads((RAW / "_index.json").read_text())
    existing = {}
    out_path = ROOT / "data" / "cases.json"
    if out_path.exists():
        existing = {
            (c["id"], o["date"]): o
            for c in json.loads(out_path.read_text()).get("cases", [])
            for o in c.get("orders", [])
        }

    cases, unassigned = [], []
    assigned_tids = set()

    for spec in CURATION["tracked_cases"]:
        hits = [d for d in index.values() if doc_matches(spec, d)]
        for d in hits:
            assigned_tids.add(str(d["tid"]))
        orders = build_timeline(spec, collapse_by_date(hits), existing)
        case = {k: v for k, v in spec.items()
                if k not in ("match", "match_source", "match_query", "web_watch", "date_min",
                             "date_max", "order_notes", "manual_orders")}
        case["orders"] = orders
        case["order_count"] = len(orders)
        case["first_order"] = orders[0]["date"] if orders else None
        case["latest_order"] = orders[-1]["date"] if orders else None
        cases.append(case)

    for tid_s, d in index.items():
        if tid_s not in assigned_tids:
            unassigned.append({
                "tid": d["tid"], "date": d.get("publishdate"),
                "title": clean(d["title"]), "queries": sorted(set(d["queries"])),
                "docsource": d.get("docsource"),
            })

    notable = []
    for nj in CURATION["notable_judgments"]:
        notable.append({**nj, "link": f"https://indiankanoon.org/doc/{nj['tid']}/"})

    # Accountability Ledger: join each direction to its case title + order link
    case_titles = {c["id"]: c["title"] for c in cases}
    case_courts = {c["id"]: c.get("court") or SUPREME_COURT for c in cases}
    directions = []
    dir_path = ROOT / "pipeline" / "directions.json"
    if dir_path.exists():
        for d in json.loads(dir_path.read_text()).get("directions", []):
            directions.append({
                **d,
                "case_title": case_titles.get(d.get("case_id"), d.get("case_id", "")),
                "court": case_courts.get(d.get("case_id"), SUPREME_COURT),
                # order_link: an order read from the Court's own site, not yet on Indian Kanoon
                "link": (f"https://indiankanoon.org/doc/{d['order_tid']}/" if d.get("order_tid")
                         else d.get("order_link")),
            })
        directions.sort(key=lambda x: (x.get("due") or "9999-99-99"))

    registry = {
        "meta": {
            "built": date.today().isoformat(),
            "source": "Indian Kanoon API (doctypes: supremecourt + scorders; High Court cases by case number)",
            "raw_docs": len(index),
            "assigned_docs": len(assigned_tids),
        },
        "cases": cases,
        "notable_judgments": sorted(notable, key=lambda x: x["date"], reverse=True),
        "directions": directions,
        "borderline_excluded": CURATION["borderline_excluded"],
        "new_this_refresh": [],
    }
    out_path.write_text(json.dumps(registry, indent=1, ensure_ascii=False))
    (RAW / "_unassigned.json").write_text(json.dumps(unassigned, indent=1, ensure_ascii=False))

    print(f"cases.json: {len(cases)} cases, {len(notable)} notable judgments, {len(directions)} directions")
    for c in cases:
        print(f"  {c['order_count']:4d} orders  {c['first_order']} → {c['latest_order']}  [{c['status']:8s}]  {c['title'][:60]}")
    print(f"unassigned: {len(unassigned)} docs (audit file written)")


if __name__ == "__main__":
    main()
