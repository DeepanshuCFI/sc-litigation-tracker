# SC Road Safety Litigation Tracker

Curated tracker of road-safety litigation in the Supreme Court of India — systemic/PIL
matters with order-by-order timelines, plus a notable-judgments feed for precedent-setting
motor accident compensation rulings. High Courts are phase 2 (`court` field exists from day one).

**Owner:** Crashfree India (Vision Zero Trust) · deepanshu@crashfreeindia.org
**Dashboard:** served from `docs/` via GitHub Pages.

## How it runs (fully autonomous)
Every Tuesday 08:10 IST, GitHub Actions ([weekly-refresh.yml](.github/workflows/weekly-refresh.yml)):
1. `pipeline/refresh.py` — searches Indian Kanoon (SC judgments + daily orders, ~40-day window),
   merges new hits, rebuilds registry + dashboard, writes `data/refresh_report.json`
2. `pipeline/auto_curate.py` — Claude (claude-opus-5, on the Claude subscription via the
   `claude` CLI) classifies new candidates per the inclusion rule and writes gists for new
   orders in tracked cases; updates `pipeline/curation.json`. Work is queued in
   `data/curation_pending.json` and leaves the queue only once curated, so a week where the
   LLM cannot be reached is retried by the next run instead of being lost
3. Commits and pushes — GitHub Pages redeploys the dashboard automatically

Secrets required: `IK_API_TOKEN` (Indian Kanoon), `CLAUDE_CODE_OAUTH_TOKEN` (curation, from
`claude setup-token`).

Tests: `python3 -m unittest discover -s tests -v`

## Architecture
- `pipeline/ik_client.py` — Indian Kanoon API client (search / doc / docmeta), stdlib + certifi
- `pipeline/seeds.json` — seed cases + discovery query battery
- `pipeline/curation.json` — the human/LLM-curated case metadata (single source of truth)
- `pipeline/directions.json` — the Accountability Ledger: government directions with deadlines
- `pipeline/build_registry.py` — curation + directions + raw hits → `data/cases.json`
- `pipeline/build_dashboard.py` — `data/cases.json` → `docs/index.html` (self-contained, CFI design system)
- `data/raw/_index.json` — all hits ever seen (dedupe state); `_unassigned.json` — audit trail

## The Accountability Ledger
`directions.json` records concrete directions the Court gave a government duty-bearer, each with
the granted period converted to an absolute `due` date. The dashboard computes status LIVE
(overdue / due-soon / upcoming) from `due` vs today, so a deadline flips to overdue on its own
even between refreshes. Explicit `status` (missed/complied/ongoing) overrides the date, and is
set only when a later tracked order confirms it. `auto_curate.py` extracts new deadline-bearing
directions from each new order weekly. Honesty rule: "deadline passed" ≠ "government failed";
"non-compliance recorded" is used only where the Court's own later order says so. Optional
`compliance_events` on a direction record dated facts of partial compliance (e.g. which States
filed affidavits) without changing its status.

## Citation-follow sweep (quarterly)
Phrase discovery misses cases that never use a seed phrase. `python3 pipeline/citation_sweep.py`
(~₹2–5) walks the citation graph instead: for each principal order in seeds.json →
`citation_follow`, it fetches the SC cases that cite it and reports anything not already in the
raw index to `data/citation_sweep_report.json` for operator classification. Run quarterly —
IK's citation graph fills in slowly, so weekly would be waste.

Rebuild chain after editing curation.json:
`python3 pipeline/build_registry.py && python3 pipeline/build_dashboard.py`

## High Courts (demo branch `high-courts-demo`, 22 Dec 2026 — not merged)
A short, hand-picked list of High Court suo motu matters sits in its own section of the page.
It is not a sweep of every High Court.
- A case with a `court` other than the Supreme Court goes to the High Courts section. Its
  directions are listed on the case and stay out of the Supreme Court ledger and every headline count.
- Matching (`build_registry.doc_matches`): `match_source` pins the court as Indian Kanoon names it
  (`Chattisgarh High Court`, their spelling); `match_query` requires the document to have been found
  by the case-number query, because Indian Kanoon gives every Chhattisgarh suo motu PIL the same title.
- Seed a High Court case in `pipeline/seeds.json` by case number and doctype
  (`"WPPIL No. 37 of 2024" doctypes:chattisgarh`), then run `python3 pipeline/backfill_seed.py <seed-id>`
  once to pull its earlier orders (Rs 0.50 a search page). The weekly refresh keeps it current after that.
- Indian Kanoon does not carry every High Court's order sheets (the Rajasthan matter has none). Such a
  case is kept by hand (`manual_orders` with a link and a named source) and marked `"web_watch": true`.
  `pipeline/hc_watch.py` then checks the web for it each week and writes `data/hc_watch.json`: a review
  queue for a person to verify, never the page.
- High Courts set deadlines as dates ("before the next date"). `compute_due` reads `by 9 October 2026`
  as the due date; the extra extraction rule applies to High Court orders only.

## Curation backend: subscription or API
`LLM_BACKEND` chooses who answers `auto_curate.ask()`:
- `cli` (the default in code): the Claude subscription through `claude -p`. Needs `CLAUDE_CODE_OAUTH_TOKEN`.
- `api` (set in the workflow on this branch): the Claude API, `pipeline/llm_api.py`, model
  `claude-opus-5-5`. Needs the `ANTHROPIC_API_KEY` secret. Every call is priced from the usage the API
  returns and added to `data/api_spend.json`; a call that could take the month past
  `LLM_MONTHLY_CAP_USD` (30) or the run past `LLM_RUN_CAP_USD` (5) is not sent, the work stays queued
  and the run fails loudly. Keep the account on prepaid credits with auto-reload off: that is the hard
  ceiling, the cap in code is the early warning.

## Data source
Indian Kanoon API (api.indiankanoon.org). Costs: search ₹0.50/page, doc ₹0.20, docmeta ₹0.02.
Weekly refresh ≈ ₹15–20. SC daily orders are `doctypes:scorders`; judgments are `doctypes:supremecourt`.
Note: the API requires POST + a custom User-Agent (Cloudflare bans the default Python UA).

## Inclusion rule (curation boundary)
Track a case if it seeks or produces **systemic relief** (directions, guidelines, monitoring,
policy change) on road safety. Exclude individual compensation appeals unless the ruling
sets precedent (then it goes to `notable_judgments`, not `cases`).

Order gists are working summaries for advocacy tracking, not legal advice; every order links
to its full text on Indian Kanoon.
