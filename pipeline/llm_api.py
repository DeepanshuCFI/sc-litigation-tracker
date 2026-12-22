#!/usr/bin/env python3
"""Claude API backend for the weekly curation, with a spend cap.

The tracker's curation has run on Deepanshu's Claude subscription (`claude -p`)
since 2 Nov 2026. This is the other backend: the metered Claude API, chosen with
LLM_BACKEND=api. It needs no logged-in machine and no yearly token, so the
weekly run stands on its own. It costs money per call, so every call is priced,
written down and checked against two limits before it is sent:

  LLM_MONTHLY_CAP_USD  default 30  what a calendar month may cost in all
  LLM_RUN_CAP_USD      default 5   what one run may cost, so a single bad run
                                   cannot use up the month

The record is data/api_spend.json. It is committed with the rest of data/, which
is what lets a fresh CI runner know what earlier runs spent.

These limits are this code's own. The hard ceiling is on Anthropic's side:
prepaid credits with auto-reload switched off. Keep both.

Credentials: ANTHROPIC_API_KEY in the environment (a repository secret in CI).
"""

import json
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEND_PATH = ROOT / "data" / "api_spend.json"

MODEL = os.environ.get("LLM_API_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("LLM_API_EFFORT", "high")   # the model's own default is medium
MAX_TOKENS = 16000
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_RESUMES = 5   # a web-search turn the server paused is continued this many times at most

# US dollars per million tokens (input, output): Anthropic's published API
# prices as read on 22 Dec 2026. A model missing from this table is priced at
# the dearest row, so an unknown model can only be over-counted against the cap.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-opus-5": (5.00, 25.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
WEB_SEARCH_USD = 0.01          # $10 per 1,000 searches; web fetch has no charge of its own
CACHE_WRITE, CACHE_READ = 1.25, 0.10
# A cached read costs 0.05x of input on this model (Anthropic's prompt caching
# page, read 22 Dec 2026). Any other model is counted at 0.10x, which can only
# over-count against the cap.
CACHE_READ_BY_MODEL = {"claude-opus-5-5": 0.05}
# worst-case input a web step can pull in, for the check made before sending
TOKENS_PER_SEARCH, TOKENS_PER_FETCH = 15000, 25000

# The web step. Each search or page it opens is re-read on every later step of
# the same request, so its cost grows with the square of the number of steps
# unless those re-reads come from the prompt cache. The larger limits a caller
# asks for are therefore used only once a web call has been seen reading from
# the cache; until then, and after any call that should have and did not, the
# step keeps to the limits below. The first live web call on 22 Dec 2026 ran at
# these limits with no caching: about 328,000 input tokens for ten searches and
# pages, or roughly 6,000 tokens for each one.
BASE_SEARCHES, BASE_FETCHES = 6, 4
FETCH_MAX_CONTENT_TOKENS = 20000     # a long page is cut here before it is read
TOKENS_PER_WEB_USE_CACHED = 10000    # the 6,000 measured, with room to spare
MIN_CACHE_READ = 5000                # fewer cached tokens read back than this is not proof

RUN = {"usd": 0.0, "calls": 0, "input_tokens": 0, "output_tokens": 0, "web_searches": 0,
       "cache_read_tokens": 0, "cache_write_tokens": 0}
_CLIENT = {"client": None}

# Errors that mean "no call will work until a person does something", by class
# name so an SDK version without one of them still imports.
_ACCOUNT_ERRORS = {
    "AuthenticationError": "API key refused - check the ANTHROPIC_API_KEY secret",
    "PermissionDeniedError": "API key lacks permission for this request",
    "PaymentRequiredError": "API account needs payment - credits are used up",
    "EnforcedSpendLimitReachedError": "the API account's own spend limit is reached",
    "ContractSpendLimitReachedError": "the API account's own spend limit is reached",
    "OrganizationOnHoldError": "the API organisation is on hold",
    "RateLimitError": "API rate limit still hit after the SDK's retries",
    "APIConnectionError": "could not reach the API",
    "APITimeoutError": "the API timed out after the SDK's retries",
}


class Unavailable(RuntimeError):
    """Nothing more can be sent this run: no credentials, no budget, account refused."""


def monthly_cap() -> float:
    return float(os.environ.get("LLM_MONTHLY_CAP_USD", "30"))


def run_cap() -> float:
    return float(os.environ.get("LLM_RUN_CAP_USD", "5"))


def month_key(today: date = None) -> str:
    return (today or date.today()).strftime("%Y-%m")


def load_spend() -> dict:
    spend = json.loads(SPEND_PATH.read_text()) if SPEND_PATH.exists() else {}
    spend.setdefault("months", {})
    return spend


def spent_this_month() -> float:
    return float(load_spend()["months"].get(month_key(), {}).get("usd", 0.0))


def _price(model: str) -> tuple:
    return PRICES.get(model) or max(PRICES.values())


def _get(obj, name, default=0):
    """Read a field from an SDK object or a plain dict."""
    v = obj.get(name, default) if isinstance(obj, dict) else getattr(obj, name, default)
    return default if v is None else v


def cost_usd(model: str, usage) -> float:
    """What one response cost, from the usage block the API returned with it."""
    p_in, p_out = _price(model)
    tokens_in = (_get(usage, "input_tokens")
                 + CACHE_WRITE * _get(usage, "cache_creation_input_tokens")
                 + CACHE_READ_BY_MODEL.get(model, CACHE_READ) * _get(usage, "cache_read_input_tokens"))
    searches = _get(_get(usage, "server_tool_use", {}) or {}, "web_search_requests")
    return (tokens_in * p_in + _get(usage, "output_tokens") * p_out) / 1e6 + searches * WEB_SEARCH_USD


def worst_case_usd(prompt_chars: int, max_tokens: int, searches: int = 0, fetches: int = 0,
                   rounds: int = 1) -> float:
    """An upper estimate of a call's cost, made before sending it. About 2.5
    characters a token is deliberately pessimistic for English legal text."""
    p_in, p_out = _price(MODEL)
    tokens_in = prompt_chars / 2.5 + searches * TOKENS_PER_SEARCH + fetches * TOKENS_PER_FETCH
    return rounds * (tokens_in * p_in + max_tokens * p_out) / 1e6 + searches * WEB_SEARCH_USD


def worst_case_web_usd(prompt_chars: int, max_tokens: int, searches: int, fetches: int) -> float:
    """An upper estimate for a web call whose re-reads come from the cache: each
    search or page is written to the cache once, then read back on every later
    step. Sized from the one live run on record, so it is an estimate."""
    p_in, p_out = _price(MODEL)
    uses = searches + fetches
    new = prompt_chars / 2.5 + uses * TOKENS_PER_WEB_USE_CACHED
    reread = CACHE_READ_BY_MODEL.get(MODEL, CACHE_READ) * new * uses / 2
    return ((CACHE_WRITE * new + reread) * p_in + max_tokens * p_out) / 1e6 + searches * WEB_SEARCH_USD


def web_cache_working() -> bool:
    """True once a web call has been seen reading its own results back from the
    prompt cache, and no later call has failed to. Kept with the month's spend."""
    return bool(load_spend().get("web_cache", {}).get("working"))


def note_web_cache(cache_read_tokens: int, web_uses: int) -> None:
    """Record what the last web call showed. A call that made fewer than two
    searches or page opens had nothing to re-read, so it proves nothing."""
    working = cache_read_tokens >= MIN_CACHE_READ
    if not working and web_uses < 2:
        return
    spend = load_spend()
    spend["web_cache"] = {"working": working, "seen": date.today().isoformat(),
                          "cache_read_tokens": cache_read_tokens, "web_uses": web_uses}
    SPEND_PATH.write_text(json.dumps(spend, indent=1, ensure_ascii=False))


def reserve(worst: float) -> None:
    """Refuse the call if it could take the month, or this run, past its limit."""
    month = spent_this_month()
    if month + worst > monthly_cap():
        raise Unavailable(
            f"API budget: ${month:.2f} of the ${monthly_cap():.2f} monthly limit is spent "
            f"({month_key()}) and the next call could cost up to ${worst:.2f}. Not sent. "
            f"Work stays queued until next month, or raise LLM_MONTHLY_CAP_USD.")
    if RUN["usd"] + worst > run_cap():
        raise Unavailable(
            f"API budget: this run has spent ${RUN['usd']:.2f} of its ${run_cap():.2f} limit "
            f"and the next call could cost up to ${worst:.2f}. Not sent. The rest stays queued.")


def record(model: str, usage, label: str) -> float:
    """Add one response's cost to this run and to the month, on disk at once so a
    crash later in the run cannot lose it."""
    usd = cost_usd(model, usage)
    searches = _get(_get(usage, "server_tool_use", {}) or {}, "web_search_requests")
    RUN["usd"] += usd
    RUN["calls"] += 1
    RUN["input_tokens"] += _get(usage, "input_tokens")
    RUN["output_tokens"] += _get(usage, "output_tokens")
    RUN["web_searches"] += searches
    cache_read = _get(usage, "cache_read_input_tokens")
    cache_write = _get(usage, "cache_creation_input_tokens")
    RUN["cache_read_tokens"] = RUN.get("cache_read_tokens", 0) + cache_read
    RUN["cache_write_tokens"] = RUN.get("cache_write_tokens", 0) + cache_write
    spend = load_spend()
    m = spend["months"].setdefault(month_key(), {
        "usd": 0.0, "calls": 0, "input_tokens": 0, "output_tokens": 0, "web_searches": 0})
    if cache_read or cache_write:
        m["cache_read_tokens"] = m.get("cache_read_tokens", 0) + cache_read
        m["cache_write_tokens"] = m.get("cache_write_tokens", 0) + cache_write
    m["usd"] = round(m["usd"] + usd, 4)
    m["calls"] += 1
    m["input_tokens"] += _get(usage, "input_tokens")
    m["output_tokens"] += _get(usage, "output_tokens")
    m["web_searches"] = m.get("web_searches", 0) + searches
    spend["cap_usd"] = monthly_cap()
    spend["last_call"] = {"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                          "model": model, "label": label, "usd": round(usd, 4)}
    SPEND_PATH.write_text(json.dumps(spend, indent=1, ensure_ascii=False))
    return usd


def run_summary() -> dict:
    """For the curation log: what this run cost and where the month stands."""
    return {"model": MODEL, "effort": EFFORT, "calls": RUN["calls"],
            "run_usd": round(RUN["usd"], 4), "month": month_key(),
            "month_usd": round(spent_this_month(), 4), "monthly_cap_usd": monthly_cap(),
            "input_tokens": RUN["input_tokens"], "output_tokens": RUN["output_tokens"],
            "web_searches": RUN["web_searches"],
            "cache_read_tokens": RUN.get("cache_read_tokens", 0),
            "cache_write_tokens": RUN.get("cache_write_tokens", 0),
            "web_limits": "raised" if web_cache_working() else "base"}


def set_client(client) -> None:
    """Tests hand in a stand-in client here."""
    _CLIENT["client"] = client


def _client():
    if _CLIENT["client"] is not None:
        return _CLIENT["client"]
    try:
        import anthropic
    except ImportError:
        raise Unavailable("anthropic SDK not installed - pip install anthropic")
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        raise Unavailable("LLM_BACKEND=api but ANTHROPIC_API_KEY is not set")
    _CLIENT["client"] = anthropic.Anthropic()
    return _CLIENT["client"]


def _account_problem(e: Exception):
    """A message when the error is the account's or the network's, else None."""
    for cls in type(e).__mro__:
        if cls.__name__ in _ACCOUNT_ERRORS:
            return f"{_ACCOUNT_ERRORS[cls.__name__]}: {str(e)[:200]}"
    text = str(e).lower()
    if "credit balance" in text:
        return f"API credits are used up: {str(e)[:200]}"
    if getattr(e, "status_code", 0) in (500, 502, 503, 504, 529):
        return f"the API is failing on its side (HTTP {e.status_code}) after retries"
    return None


def _is_bad_request(e: Exception) -> bool:
    return getattr(e, "status_code", 0) == 400 or type(e).__name__ == "BadRequestError"


def _send(client, kwargs: dict, plain: dict = None):
    """One request. Sent with refusal fallbacks switched on, so a request the
    model declines for policy reasons is retried by the server on its default
    substitute instead of coming back empty.

    A 400 here is not about one document: it means the request shape is wrong
    (a beta the account lacks, a schema the API will not take). So it is tried
    once more in the plainest form, `plain`, and if that is refused too the
    backend is treated as down, which keeps the work queued and fails the run,
    rather than each order being charged a failed attempt."""
    try:
        return client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **kwargs)
    except Exception as e:
        problem = _account_problem(e)
        if problem:
            raise Unavailable(problem)
        if not _is_bad_request(e):
            raise RuntimeError(f"API error: {str(e)[:300]}")
        first = str(e)[:200]
    try:
        return client.messages.create(**(plain or kwargs))
    except Exception as e:
        problem = _account_problem(e)
        if problem:
            raise Unavailable(problem)
        if _is_bad_request(e):
            raise Unavailable(f"the API rejects this request's shape: {first} / then: {str(e)[:200]}")
        raise RuntimeError(f"API error: {str(e)[:300]}")


def _text(resp) -> str:
    return "".join(_get(b, "text", "") for b in _get(resp, "content", []) or []
                   if _get(b, "type", "") == "text")


def parse_object(text: str, schema: dict) -> dict:
    """The JSON object in a reply. With structured outputs the reply is the
    object; after a web step it follows prose, so take the last one that parses."""
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    body = m.group(1) if m else text
    end = body.rfind("}")
    starts = [i for i, ch in enumerate(body) if ch == "{"]
    out = None
    for start in starts:               # outermost object first
        if start > end:
            break
        try:
            out = json.loads(body[start:end + 1])
            break
        except json.JSONDecodeError:
            continue
    if not isinstance(out, dict):
        raise RuntimeError(f"no JSON object in reply: {text[:200]}")
    missing = [k for k in schema.get("required", []) if k not in out]
    if missing:
        raise RuntimeError(f"reply missing required keys {missing}")
    return out


def _schema_note(schema: dict) -> str:
    return ("Return a SINGLE JSON object matching this JSON schema exactly. No prose, no "
            "markdown fence, no commentary - the object only.\nSCHEMA:\n"
            + json.dumps(schema, ensure_ascii=False))


def _check_stop(resp) -> None:
    stop = _get(resp, "stop_reason", "")
    if stop == "refusal":
        raise RuntimeError("the model declined this document (stop_reason: refusal)")
    if stop == "max_tokens":
        raise RuntimeError(f"reply cut off at max_tokens={MAX_TOKENS}")


def ask_json(system: str, user: str, schema: dict, label: str = "curation") -> dict:
    """One structured call: the schema is enforced by the API, not just asked for."""
    client = _client()
    reserve(worst_case_usd(len(system) + len(user) + len(json.dumps(schema)), MAX_TOKENS))
    base = dict(model=MODEL, max_tokens=MAX_TOKENS, system=system,
                messages=[{"role": "user", "content": user}], thinking={"type": "adaptive"})
    strict = dict(base, output_config={"effort": EFFORT,
                                       "format": {"type": "json_schema", "schema": schema}})
    plain = dict(base, system=f"{system}\n\n{_schema_note(schema)}",
                 output_config={"effort": EFFORT})
    resp = _send(client, strict, plain)
    record(_get(resp, "model", MODEL) or MODEL, _get(resp, "usage", {}), label)
    _check_stop(resp)
    return parse_object(_text(resp), schema)


def _web_uses(usage) -> int:
    tools = _get(usage, "server_tool_use", {}) or {}
    return _get(tools, "web_search_requests") + _get(tools, "web_fetch_requests")


def _web_tools(searches: int, fetches: int) -> list:
    return [{"type": "web_search_20260318", "name": "web_search", "max_uses": searches},
            {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": fetches,
             "max_content_tokens": FETCH_MAX_CONTENT_TOKENS}]


def research(system: str, user: str, schema: dict, max_searches: int = BASE_SEARCHES,
             max_fetches: int = BASE_FETCHES, label: str = "web") -> dict:
    """A call that may search the web and open pages before it answers.

    Citations and an enforced output schema cannot be combined, so the schema
    goes in the prompt here and the reply is parsed. The server can pause a long
    web turn (stop_reason pause_turn); the turn is then sent back to continue.

    Prompt caching is switched on for the request, which makes the API cache
    each search result and page before its next step, so later steps read what
    was gathered at the cached price. Limits above the base ones are used only
    while that is known to be working (see web_cache_working)."""
    client = _client()
    raised = web_cache_working()
    searches = max_searches if raised else min(max_searches, BASE_SEARCHES)
    fetches = max_fetches if raised else min(max_fetches, BASE_FETCHES)
    messages = [{"role": "user", "content": f"{user}\n\nWhen you have finished looking, "
                 f"{_schema_note(schema)}"}]
    prompt_chars = len(system) + len(messages[0]["content"])
    if raised:
        worst = worst_case_web_usd(prompt_chars, MAX_TOKENS, searches, fetches)
    else:
        worst = worst_case_usd(prompt_chars, MAX_TOKENS, searches, fetches)
    reserve(worst)
    resp, cache_read, uses = None, 0, 0
    for _ in range(MAX_RESUMES + 1):
        base = dict(model=MODEL, max_tokens=MAX_TOKENS, system=system, messages=messages,
                    thinking={"type": "adaptive"}, output_config={"effort": EFFORT})
        cached = dict(base, tools=_web_tools(searches, fetches), cache_control={"type": "ephemeral"})
        # if the API will not take the cached shape, fall back to the request as
        # it was first sent on 22 Dec 2026: no caching, and so the base limits
        plain = dict(base, tools=_web_tools(min(searches, BASE_SEARCHES), min(fetches, BASE_FETCHES)))
        resp = _send(client, cached, plain)
        usage = _get(resp, "usage", {})
        record(_get(resp, "model", MODEL) or MODEL, usage, label)
        cache_read += _get(usage, "cache_read_input_tokens")
        uses += _web_uses(usage)
        if _get(resp, "stop_reason", "") != "pause_turn":
            break
        messages.append({"role": "assistant", "content": _get(resp, "content", [])})
        # a continued turn re-reads what it has gathered: check the budget again
        reserve(worst)
    else:
        note_web_cache(cache_read, uses)
        raise RuntimeError(f"web step still paused after {MAX_RESUMES} continuations")
    note_web_cache(cache_read, uses)
    _check_stop(resp)
    return parse_object(_text(resp), schema)
