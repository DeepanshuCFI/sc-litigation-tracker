#!/usr/bin/env python3
"""Weekly refresh: search for new SC orders/judgments since the last refresh,
merge into the raw index, rebuild the registry and dashboard, and report
what changed so the operator (Claude session) can curate.

Usage: python3 refresh.py [--days-back N]   (default 40 — covers weekly cadence
plus Indian Kanoon's indexing lag with generous overlap; dedup makes re-fetch harmless)
"""

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ik_client

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
# abort once this many queries have been attempted and every one failed
ALL_FAIL_ABORT_AFTER = 5
SEEDS = json.loads((ROOT / "pipeline" / "seeds.json").read_text())


def all_queries() -> list:
    qs = [q for c in SEEDS["seed_cases"] for q in c["search_queries"]]
    qs += SEEDS["discovery_queries"]
    both = []
    for q in qs:
        both.append(q)
        # Supreme Court queries run twice (judgments, then daily orders). A High
        # Court query names its own doctype and runs once: without this check it
        # was appended twice and paid for twice.
        twin = q.replace("doctypes:supremecourt", "doctypes:scorders")
        if twin != q:
            both.append(twin)
    return both


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days-back", type=int, default=40)
    args = ap.parse_args()

    # if refreshes have been failing/skipped, widen the window to cover the gap
    # (plus IK indexing lag) instead of silently missing the missed weeks
    days_back = args.days_back
    report_path = ROOT / "data" / "refresh_report.json"
    if report_path.exists():
        try:
            last = date.fromisoformat(json.loads(report_path.read_text())["refresh_date"])
            gap = (date.today() - last).days
            if gap + 21 > days_back:
                days_back = gap + 21
                print(f"  last refresh {last} — widening window to {days_back} days", file=sys.stderr)
        except (KeyError, ValueError):
            pass

    fromdate = (date.today() - timedelta(days=days_back)).strftime("%d-%m-%Y")
    index = json.loads((RAW / "_index.json").read_text())
    before_tids = set(index.keys())
    old_reg = json.loads((ROOT / "data" / "cases.json").read_text())
    old_counts = {c["id"]: c["order_count"] for c in old_reg["cases"]}

    pages = 0
    new_docs = []
    queries = all_queries()
    failed = []        # queries whose IK call raised (HTTP 4xx/5xx after retries)
    attempted = 0
    for q in queries:
        full_q = f"{q} fromdate:{fromdate}"
        attempted += 1
        try:
            docs = ik_client.search_all(full_q, max_pages=5, delay=1.0)
        except SystemExit as e:
            print(f"  QUERY FAILED (continuing): {full_q}: {e}", file=sys.stderr)
            failed.append({"query": q, "error": str(e)[:200]})
            # Fail LOUD, not quiet: when nothing has succeeded yet, the API is
            # down for us (token/credit/permission), not one flaky query.
            # Bail before touching the index, registry or refresh_report so
            # (a) the workflow's failure step fires and (b) refresh_date keeps
            # pointing at the last GOOD run, which widens the window later.
            # Lesson from 22 Sep–6 Oct 2026: 68/68 queries 403'd for two weeks
            # while the runs went green and the dashboard looked merely quiet.
            if len(failed) == attempted and attempted >= ALL_FAIL_ABORT_AFTER:
                sys.exit(
                    f"REFRESH ABORTED: first {attempted} IK queries all failed "
                    f"({failed[-1]['error']}). Nothing written. Check the IK API "
                    f"token / account balance, then re-run."
                )
            continue
        pages += max(1, (len(docs) + 9) // 10)
        for d in docs:
            tid = str(d.get("tid"))
            if tid not in index:
                index[tid] = {
                    "tid": d.get("tid"), "title": d.get("title"),
                    "publishdate": d.get("publishdate"), "docsource": d.get("docsource"),
                    "headline": (d.get("headline") or "")[:400],
                    "citation": d.get("citation"), "queries": [],
                }
                new_docs.append(index[tid])
            if q not in index[tid]["queries"]:
                index[tid]["queries"].append(q)
        time.sleep(0.5)

    if failed and len(failed) == len(queries):
        sys.exit(f"REFRESH ABORTED: all {len(queries)} IK queries failed "
                 f"({failed[-1]['error']}). Nothing written.")
    if failed:
        print(f"  WARNING: {len(failed)}/{len(queries)} queries failed — results "
              f"are partial; see failed_queries in refresh_report.json", file=sys.stderr)

    (RAW / "_index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))

    # rebuild registry (preserves existing gists via its merge logic)
    subprocess.run([sys.executable, str(ROOT / "pipeline" / "build_registry.py")], check=True)

    # flag cases whose timelines grew (and by how many orders, so curation
    # can gist every new order, not just the newest)
    reg = json.loads((ROOT / "data" / "cases.json").read_text())
    grew = [c["id"] for c in reg["cases"] if c["order_count"] > old_counts.get(c["id"], 0)]
    new_order_counts = {c["id"]: c["order_count"] - old_counts.get(c["id"], 0)
                        for c in reg["cases"] if c["id"] in grew}
    reg["new_this_refresh"] = grew
    reg["meta"]["built"] = date.today().isoformat()
    (ROOT / "data" / "cases.json").write_text(json.dumps(reg, indent=1, ensure_ascii=False))

    # rebuild dashboard
    subprocess.run([sys.executable, str(ROOT / "pipeline" / "build_dashboard.py")], check=True)

    # operator report
    def ctitle(t):
        return re.sub(r"<[^>]+>", "", t or "")
    # "Unassigned" means no tracked case's title pattern matched it. Do NOT derive
    # this from the timeline tids: a judgment and its daily-order copy share a date
    # and collapse to one entry, so the twin's tid is missing from the timeline and
    # was reported as a new candidate (18 Nov 2026: the Phalodi judgment was then
    # filed as a second Phalodi case). build_registry writes the real list.
    unassigned_tids = {str(u["tid"]) for u in
                       json.loads((RAW / "_unassigned.json").read_text())}
    unassigned_all = [d for d in new_docs if str(d["tid"]) in unassigned_tids]
    # The classifier and its inclusion rule are written for the Supreme Court.
    # A High Court document no case claimed (a tagged matter, another PIL that
    # cites the tracked case number) is listed for a person to look at instead.
    is_sc = lambda d: "supreme court" in (d.get("docsource") or "supreme court").lower()
    unassigned_new = [d for d in unassigned_all if is_sc(d)]
    high_court_unassigned = [d for d in unassigned_all if not is_sc(d)]
    # ledger deadlines that crossed 'due' since the last refresh — the flip to
    # overdue happens client-side and would otherwise go unannounced
    week_ago = (date.today() - timedelta(days=7)).isoformat()
    today_iso = date.today().isoformat()
    newly_overdue = [
        {"id": d["id"], "authority": d["authority"], "due": d["due"],
         "directive": d["directive"][:100]}
        for d in json.loads((ROOT / "pipeline" / "directions.json").read_text())["directions"]
        if d.get("due") and week_ago < d["due"] <= today_iso and not d.get("status")
    ]

    # hearings that have happened with no order fetched yet — IK indexing lags
    # a few days after big hearings; this tells the operator when to check the
    # SC website manually instead of waiting for next Tuesday
    def parse_listing(s):
        m = re.search(r"(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})", s or "")
        if not m:
            return None
        try:
            from datetime import datetime
            return datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%d %B %Y").date().isoformat()
        except ValueError:
            return None

    curation = json.loads((ROOT / "pipeline" / "curation.json").read_text())
    latest_by_id = {c["id"]: c.get("latest_order") for c in reg["cases"]}
    stale_listings = []
    for spec in curation["tracked_cases"]:
        listed = parse_listing(spec.get("next_listing"))
        if listed and listed <= today_iso and (latest_by_id.get(spec["id"]) or "") < listed:
            stale_listings.append({
                "case": spec["id"], "listed_for": listed,
                "latest_order_on_record": latest_by_id.get(spec["id"]),
                "note": "hearing date passed with no order fetched yet — check the court's website / IK directly",
            })

    report = {
        "refresh_date": today_iso,
        "fromdate_window": fromdate,
        "search_pages": pages,
        "approx_cost_inr": round(pages * 0.5, 1),
        "new_docs_total": len(new_docs),
        "queries_total": len(queries),
        "queries_failed": len(failed),
        "failed_queries": failed,
        "cases_with_new_orders": grew,
        "new_order_counts": new_order_counts,
        "newly_overdue": newly_overdue,
        "stale_listings": stale_listings,
        "new_unassigned_candidates": [
            {"tid": d["tid"], "date": d["publishdate"], "title": ctitle(d["title"]),
             "headline": ctitle(d.get("headline") or "")[:200]}
            for d in sorted(unassigned_new, key=lambda x: x.get("publishdate") or "")
        ],
        "high_court_unassigned": [
            {"tid": d["tid"], "date": d["publishdate"], "title": ctitle(d["title"]),
             "court": d.get("docsource")}
            for d in sorted(high_court_unassigned, key=lambda x: x.get("publishdate") or "")
        ],
    }
    (ROOT / "data" / "refresh_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
