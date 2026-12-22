#!/usr/bin/env python3
"""Pull one seed case's whole history into the raw index, once.

The weekly refresh only looks back about 40 days. A case added to the tracker
after it began (a High Court matter running since 2024, say) needs its earlier
orders fetched once; after that the weekly refresh keeps it current.

Usage: python3 pipeline/backfill_seed.py <seed-id> [--pages N]

Costs Rs 0.50 per search page (ten documents a page). Adds to
data/raw/_index.json and rebuilds the registry; fetches no order text.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ik_client

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"


def merge(index: dict, docs: list, query: str) -> int:
    """Same record shape refresh.py writes. Returns how many were new."""
    added = 0
    for d in docs:
        tid = str(d.get("tid"))
        if tid not in index:
            index[tid] = {
                "tid": d.get("tid"), "title": d.get("title"),
                "publishdate": d.get("publishdate"), "docsource": d.get("docsource"),
                "headline": (d.get("headline") or "")[:400],
                "citation": d.get("citation"), "queries": [],
            }
            added += 1
        if query not in index[tid]["queries"]:
            index[tid]["queries"].append(query)
    return added


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("seed_id")
    ap.add_argument("--pages", type=int, default=6, help="most search pages per query")
    args = ap.parse_args()

    seeds = json.loads((ROOT / "pipeline" / "seeds.json").read_text())["seed_cases"]
    seed = next((s for s in seeds if s["id"] == args.seed_id), None)
    if not seed:
        sys.exit(f"no seed case with id {args.seed_id!r} in pipeline/seeds.json")

    index = json.loads((RAW / "_index.json").read_text())
    pages = added = 0
    for q in seed["search_queries"]:
        docs = ik_client.search_all(q, max_pages=args.pages, delay=1.0)
        pages += max(1, (len(docs) + 9) // 10)
        added += merge(index, docs, q)
        print(f"  {len(docs)} documents for: {q}", file=sys.stderr)
    (RAW / "_index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))
    subprocess.run([sys.executable, str(ROOT / "pipeline" / "build_registry.py")], check=True)
    print(f"backfill {args.seed_id}: {added} new documents, about {pages} search pages "
          f"(Rs {pages * 0.5:.2f})")


if __name__ == "__main__":
    main()
