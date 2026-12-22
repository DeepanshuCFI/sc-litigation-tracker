"""The Claude API backend and its spend cap (pipeline/llm_api.py).

22 Dec 2026: Deepanshu chose the metered API for the weekly run, with $30 a
month to spend. These tests pin the two promises that choice rests on: a call
that could break the limit is never sent, and every call that is sent is
written down. No test here reaches the network or needs a key.

Run: python3 -m unittest discover -s tests -v
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import auto_curate as ac  # noqa: E402
import llm_api  # noqa: E402

SCHEMA = {"type": "object", "properties": {"gist": {"type": "string"}},
          "required": ["gist"], "additionalProperties": False}


def reply(text='{"gist": "ok"}', stop="end_turn", tokens_in=9000, tokens_out=700, searches=0,
          model="claude-opus-5-5", fetches=0, cache_read=None, cache_write=None):
    usage = NS(input_tokens=tokens_in, output_tokens=tokens_out, cache_creation_input_tokens=cache_write,
               cache_read_input_tokens=cache_read,
               server_tool_use=(NS(web_search_requests=searches, web_fetch_requests=fetches)
                                if searches or fetches else None))
    return NS(content=[NS(type="thinking", thinking=""), NS(type="text", text=text)],
              stop_reason=stop, usage=usage, model=model)


class BadRequestError(Exception):
    status_code = 400


class AuthenticationError(Exception):
    status_code = 401


class FakeClient:
    """Stands in for anthropic.Anthropic(): records what was sent, replies in turn."""

    def __init__(self, beta_replies, plain_replies=()):
        self.sent, self.plain_sent = [], []
        self._beta, self._plain = list(beta_replies), list(plain_replies)
        self.beta = NS(messages=NS(create=self._create_beta))
        self.messages = NS(create=self._create_plain)

    @staticmethod
    def _next(queue):
        r = queue.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    def _create_beta(self, **kw):
        self.sent.append(kw)
        return self._next(self._beta)

    def _create_plain(self, **kw):
        self.plain_sent.append(kw)
        return self._next(self._plain)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.spend_path = Path(self.tmp.name) / "api_spend.json"
        patches = [
            mock.patch.object(llm_api, "SPEND_PATH", self.spend_path),
            mock.patch.dict(llm_api.RUN, {"usd": 0.0, "calls": 0, "input_tokens": 0,
                                          "output_tokens": 0, "web_searches": 0,
                                          "cache_read_tokens": 0, "cache_write_tokens": 0}),
            mock.patch.dict(os.environ, {"LLM_MONTHLY_CAP_USD": "30", "LLM_RUN_CAP_USD": "5"}),
            mock.patch.dict(llm_api._CLIENT, {"client": None}),
            mock.patch.dict(ac.LLM_DOWN, {"reason": None}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def spend(self):
        return json.loads(self.spend_path.read_text())

    def spent_so_far(self, usd):
        self.spend_path.write_text(json.dumps({"months": {llm_api.month_key(): {
            "usd": usd, "calls": 40, "input_tokens": 0, "output_tokens": 0, "web_searches": 0}}}))


class Pricing(Base):
    def test_a_call_is_priced_from_the_usage_the_api_returned(self):
        # 9,000 in at $4 and 700 out at $20 per million, plus two searches at a cent each
        usd = llm_api.cost_usd("claude-opus-5-5", reply(searches=2).usage)
        self.assertAlmostEqual(usd, 9000 * 4 / 1e6 + 700 * 20 / 1e6 + 0.02, places=6)

    def test_tokens_read_back_from_the_cache_are_priced_at_the_cached_rate(self):
        # 1,000 fresh, 20,000 written to the cache at 1.25x, 100,000 read back at 0.05x
        usage = reply(tokens_in=1000, tokens_out=0, cache_write=20000, cache_read=100000).usage
        self.assertAlmostEqual(llm_api.cost_usd("claude-opus-5-5", usage),
                               (1000 + 1.25 * 20000 + 0.05 * 100000) * 4 / 1e6, places=6)
        # a model with no cached rate on file is counted at 0.10x, never less
        self.assertAlmostEqual(llm_api.cost_usd("claude-opus-5", usage),
                               (1000 + 1.25 * 20000 + 0.10 * 100000) * 5 / 1e6, places=6)

    def test_an_unknown_model_is_priced_at_the_dearest_rate(self):
        usage = reply().usage
        self.assertEqual(llm_api.cost_usd("claude-some-future-model", usage),
                         llm_api.cost_usd("claude-opus-5", usage))


class Cap(Base):
    def test_every_call_is_written_to_the_months_record(self):
        client = FakeClient([reply(), reply()])
        llm_api.set_client(client)
        llm_api.ask_json("system", "order text", SCHEMA)
        llm_api.ask_json("system", "order text", SCHEMA)
        month = self.spend()["months"][llm_api.month_key()]
        self.assertEqual(month["calls"], 2)
        self.assertAlmostEqual(month["usd"], round(2 * (9000 * 4 + 700 * 20) / 1e6, 4), places=4)
        self.assertEqual(self.spend()["cap_usd"], 30.0)
        self.assertEqual(llm_api.run_summary()["calls"], 2)

    def test_a_call_that_could_pass_the_monthly_limit_is_not_sent(self):
        self.spent_so_far(29.90)
        client = FakeClient([reply()])
        llm_api.set_client(client)
        with self.assertRaises(llm_api.Unavailable) as cm:
            llm_api.ask_json("system", "x" * 24000, SCHEMA)
        self.assertEqual(client.sent, [])                    # nothing left this machine
        self.assertIn("$29.90 of the $30.00 monthly limit", str(cm.exception))
        self.assertEqual(self.spend()["months"][llm_api.month_key()]["usd"], 29.90)

    def test_one_run_cannot_spend_past_its_own_limit(self):
        with mock.patch.dict(os.environ, {"LLM_RUN_CAP_USD": "0.50"}):
            client = FakeClient([reply(tokens_in=60000, tokens_out=14000)] * 3)
            llm_api.set_client(client)
            llm_api.ask_json("system", "order", SCHEMA)       # 0.24 + 0.28 = $0.52
            with self.assertRaises(llm_api.Unavailable) as cm:
                llm_api.ask_json("system", "order", SCHEMA)
        self.assertEqual(len(client.sent), 1)
        self.assertIn("this run has spent", str(cm.exception))

    def test_a_new_month_starts_from_zero(self):
        self.spend_path.write_text(json.dumps({"months": {"2026-11": {"usd": 29.99}}}))
        self.assertEqual(llm_api.spent_this_month(), 0.0)


class Request(Base):
    def test_the_schema_is_enforced_and_fallbacks_are_on(self):
        client = FakeClient([reply()])
        llm_api.set_client(client)
        self.assertEqual(llm_api.ask_json("system", "order", SCHEMA), {"gist": "ok"})
        sent = client.sent[0]
        self.assertEqual(sent["model"], "claude-opus-5-5")
        self.assertEqual(sent["output_config"]["format"], {"type": "json_schema", "schema": SCHEMA})
        self.assertEqual(sent["output_config"]["effort"], "high")
        self.assertEqual(sent["thinking"], {"type": "adaptive"})
        self.assertEqual((sent["betas"], sent["fallbacks"]),
                         (["server-side-fallback-2026-07-01"], "default"))

    def test_a_refusal_fails_that_document_only(self):
        llm_api.set_client(FakeClient([reply(text="", stop="refusal")]))
        with self.assertRaises(RuntimeError) as cm:
            llm_api.ask_json("system", "order", SCHEMA)
        self.assertNotIsInstance(cm.exception, llm_api.Unavailable)
        self.assertEqual(self.spend()["months"][llm_api.month_key()]["calls"], 1)   # still paid for

    def test_a_rejected_request_shape_is_retried_plain_then_stops_the_run(self):
        # first 400: retried without the beta and with the schema in the prompt
        client = FakeClient([BadRequestError("fallbacks: unknown field")], [reply()])
        llm_api.set_client(client)
        self.assertEqual(llm_api.ask_json("system", "order", SCHEMA), {"gist": "ok"})
        self.assertNotIn("format", client.plain_sent[0]["output_config"])
        self.assertIn("SCHEMA:", client.plain_sent[0]["system"])
        # refused both ways: the backend is down, not this one document
        llm_api.set_client(FakeClient([BadRequestError("a")], [BadRequestError("b")]))
        with self.assertRaises(llm_api.Unavailable):
            llm_api.ask_json("system", "order", SCHEMA)

    def test_a_refused_key_stops_the_run(self):
        llm_api.set_client(FakeClient([AuthenticationError("invalid x-api-key")]))
        with self.assertRaises(llm_api.Unavailable) as cm:
            llm_api.ask_json("system", "order", SCHEMA)
        self.assertIn("API key refused", str(cm.exception))


class WebStep(Base):
    def test_a_paused_web_turn_is_continued_and_both_halves_are_paid_for(self):
        paused = reply(text="", stop="pause_turn", tokens_in=30000, tokens_out=900, searches=3)
        done = reply(text='Here is what I found.\n{"updates": [], "note": "nothing new"}',
                     tokens_in=45000, tokens_out=600, searches=1)
        client = FakeClient([paused, done])
        llm_api.set_client(client)
        schema = {"type": "object", "required": ["updates", "note"]}
        self.assertEqual(llm_api.research("system", "what happened?", schema),
                         {"updates": [], "note": "nothing new"})
        self.assertEqual([t["type"] for t in client.sent[0]["tools"]],
                         ["web_search_20260318", "web_fetch_20260318"])
        self.assertNotIn("format", client.sent[0]["output_config"])   # not with citations
        self.assertEqual([m["role"] for m in client.sent[1]["messages"]], ["user", "assistant"])
        month = self.spend()["months"][llm_api.month_key()]
        self.assertEqual((month["calls"], month["web_searches"]), (2, 4))


WEB_SCHEMA = {"type": "object", "required": ["updates", "note"]}
FOUND = '{"updates": [], "note": "nothing new"}'


def limits(request):
    return [t["max_uses"] for t in request["tools"]]


class WebLimits(Base):
    """The High Court watch asks for 12 searches and 8 pages. Re-reading that much
    without the prompt cache would cost several times more, so the larger limits
    are used only once a web call has been seen reading from the cache."""

    def research(self, client, searches=12, fetches=8):
        llm_api.set_client(client)
        return llm_api.research("system", "what happened?", WEB_SCHEMA, searches, fetches)

    def test_caching_is_asked_for_and_long_pages_are_cut(self):
        client = FakeClient([reply(text=FOUND)])
        self.research(client)
        sent = client.sent[0]
        self.assertEqual(sent["cache_control"], {"type": "ephemeral"})
        self.assertEqual(sent["tools"][1]["max_content_tokens"], llm_api.FETCH_MAX_CONTENT_TOKENS)

    def test_until_the_cache_is_seen_working_the_base_limits_hold(self):
        client = FakeClient([reply(text=FOUND, searches=6, fetches=4)])   # no cached reads at all
        self.research(client)
        self.assertEqual(limits(client.sent[0]), [6, 4])
        self.assertFalse(llm_api.web_cache_working())
        self.assertEqual(self.spend()["web_cache"]["working"], False)

    def test_once_the_cache_is_seen_working_the_larger_limits_are_used(self):
        client = FakeClient([reply(text=FOUND, searches=6, fetches=4, tokens_in=4000,
                                   cache_write=60000, cache_read=270000),
                             reply(text=FOUND, searches=12, fetches=8, cache_read=900000)])
        self.research(client)
        self.assertEqual(limits(client.sent[0]), [6, 4])
        self.assertTrue(llm_api.web_cache_working())
        self.research(client)
        self.assertEqual(limits(client.sent[1]), [12, 8])
        month = self.spend()["months"][llm_api.month_key()]
        self.assertEqual((month["cache_write_tokens"], month["cache_read_tokens"]), (60000, 1170000))
        self.assertEqual(llm_api.run_summary()["web_limits"], "raised")

    def test_a_later_call_with_no_cached_reads_drops_back_to_the_base_limits(self):
        client = FakeClient([reply(text=FOUND, searches=6, fetches=4, cache_read=270000),
                             reply(text=FOUND, searches=12, fetches=8),      # the cache did not serve it
                             reply(text=FOUND)])
        for _ in range(3):
            self.research(client)
        self.assertEqual([limits(r) for r in client.sent], [[6, 4], [12, 8], [6, 4]])

    def test_a_call_that_barely_searched_proves_nothing_either_way(self):
        client = FakeClient([reply(text=FOUND, searches=6, fetches=4, cache_read=270000),
                             reply(text=FOUND, searches=1)])
        self.research(client)
        self.research(client)
        self.assertTrue(llm_api.web_cache_working())

    def test_a_few_cached_tokens_are_not_taken_as_proof(self):
        client = FakeClient([reply(text=FOUND, searches=6, fetches=4, cache_read=900)])
        self.research(client)
        self.assertFalse(llm_api.web_cache_working())

    def test_a_smaller_request_is_never_raised(self):
        client = FakeClient([reply(text=FOUND, searches=6, fetches=4, cache_read=270000),
                             reply(text=FOUND)])
        self.research(client)
        self.research(client, searches=3, fetches=2)
        self.assertEqual(limits(client.sent[1]), [3, 2])

    def test_if_the_api_refuses_the_cached_shape_the_old_request_is_sent(self):
        self.spend_path.write_text(json.dumps({"months": {}, "web_cache": {"working": True}}))
        client = FakeClient([BadRequestError("cache_control: unexpected")],
                            plain_replies=[reply(text=FOUND, searches=6, fetches=4)])
        self.assertEqual(self.research(client), {"updates": [], "note": "nothing new"})
        self.assertEqual(limits(client.sent[0]), [12, 8])
        plain = client.plain_sent[0]
        self.assertNotIn("cache_control", plain)
        self.assertEqual(limits(plain), [6, 4])                  # uncached, so not the larger limits
        self.assertFalse(llm_api.web_cache_working())            # and it stays there next time

    def test_three_raised_checks_fit_inside_one_runs_limit(self):
        # what the weekly run does: two watched cases and the sweep for new matters
        worst = llm_api.worst_case_web_usd(3000, llm_api.MAX_TOKENS, 12, 8)
        typical = 1.30
        self.assertLess(2 * typical + worst, llm_api.run_cap())

    def test_the_watch_asks_for_twelve_searches_and_eight_pages(self):
        import hc_watch
        self.assertEqual((hc_watch.MAX_SEARCHES, hc_watch.MAX_FETCHES), (12, 8))


class Switch(Base):
    """auto_curate.ask() picks the backend from LLM_BACKEND."""

    def test_default_is_the_subscription_cli(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("LLM_BACKEND", None)
            self.assertEqual(ac.backend(), "cli")

    def test_api_backend_answers_without_touching_the_cli(self):
        llm_api.set_client(FakeClient([reply()]))
        with mock.patch.dict(os.environ, {"LLM_BACKEND": "api"}), \
             mock.patch.object(ac.subprocess, "run", side_effect=AssertionError("CLI was called")):
            self.assertEqual(ac.ask("system", "order", SCHEMA), {"gist": "ok"})

    def test_no_budget_stops_the_run_the_way_a_dead_token_does(self):
        self.spent_so_far(30.0)
        llm_api.set_client(FakeClient([reply()]))
        with mock.patch.dict(os.environ, {"LLM_BACKEND": "api"}):
            with self.assertRaises(ac.LLMUnavailable):
                ac.ask("system", "order", SCHEMA)
            self.assertIn("monthly limit", ac.LLM_DOWN["reason"])
            with self.assertRaises(ac.LLMUnavailable):       # and nothing further is tried
                ac.ask("system", "order", SCHEMA)

    def test_no_key_is_reported_not_crashed(self):
        with mock.patch.dict(os.environ, {"LLM_BACKEND": "api"}):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
            with self.assertRaises(ac.LLMUnavailable):
                ac.ask("system", "order", SCHEMA)
        self.assertRegex(ac.LLM_DOWN["reason"], "ANTHROPIC_API_KEY is not set|anthropic SDK not installed")


try:
    import anthropic
    try:
        import httpx2 as httpx     # anthropic 2.x
    except ImportError:
        import httpx               # anthropic 1.x and earlier
except ImportError:
    anthropic = None


@unittest.skipUnless(anthropic, "anthropic SDK not installed here")
class RealSdk(Base):
    """The same calls through the real SDK, with the network replaced: proves the
    SDK accepts these arguments and that its reply objects are read correctly."""

    def client(self, bodies):
        seen = []

        def handler(request):
            seen.append((request, json.loads(request.content)))
            return httpx.Response(200, json=bodies.pop(0))

        c = anthropic.Anthropic(api_key="test-key-not-real", max_retries=0,
                                http_client=httpx.Client(transport=httpx.MockTransport(handler)))
        return c, seen

    @staticmethod
    def body(text, stop="end_turn", searches=0):
        usage = {"input_tokens": 9000, "output_tokens": 700}
        if searches:
            usage["server_tool_use"] = {"web_search_requests": searches, "web_fetch_requests": 0}
        return {"id": "msg_test", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
                "content": [{"type": "text", "text": text}], "stop_reason": stop,
                "stop_sequence": None, "usage": usage}

    def test_structured_call_goes_out_in_the_documented_shape(self):
        c, seen = self.client([self.body('{"gist": "ok"}')])
        llm_api.set_client(c)
        self.assertEqual(llm_api.ask_json("system", "order", SCHEMA), {"gist": "ok"})
        request, sent = seen[0]
        self.assertEqual(request.url.path, "/v1/messages")
        self.assertIn("server-side-fallback-2026-07-01", request.headers["anthropic-beta"])
        self.assertEqual(sent["fallbacks"], "default")
        self.assertEqual(sent["output_config"], {"effort": "high",
                                                 "format": {"type": "json_schema", "schema": SCHEMA}})
        self.assertAlmostEqual(self.spend()["months"][llm_api.month_key()]["usd"], 0.05, places=4)

    def test_web_step_counts_the_searches_the_api_reports(self):
        c, seen = self.client([self.body("", stop="pause_turn", searches=2),
                               self.body('{"updates": [], "note": ""}', searches=1)])
        llm_api.set_client(c)
        llm_api.research("system", "what happened?", {"type": "object", "required": ["updates", "note"]})
        self.assertEqual(seen[1][1]["messages"][1]["role"], "assistant")
        self.assertEqual(self.spend()["months"][llm_api.month_key()]["web_searches"], 3)

    def test_web_step_goes_out_with_caching_on_and_cached_reads_are_counted(self):
        done = self.body('{"updates": [], "note": ""}', searches=6)
        done["usage"].update({"input_tokens": 4000, "cache_creation_input_tokens": 60000,
                              "cache_read_input_tokens": 270000})
        done["usage"]["server_tool_use"]["web_fetch_requests"] = 4
        c, seen = self.client([done])
        llm_api.set_client(c)
        llm_api.research("system", "what happened?", {"type": "object", "required": ["updates", "note"]}, 12, 8)
        sent = seen[0][1]
        self.assertEqual(sent["cache_control"], {"type": "ephemeral"})
        self.assertEqual(sent["tools"][1], {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": 4,
                                            "max_content_tokens": llm_api.FETCH_MAX_CONTENT_TOKENS})
        month = self.spend()["months"][llm_api.month_key()]
        self.assertEqual(month["cache_read_tokens"], 270000)
        self.assertAlmostEqual(month["usd"], (4000 + 1.25 * 60000 + 0.05 * 270000) * 4 / 1e6
                               + 700 * 20 / 1e6 + 0.06, places=4)
        self.assertTrue(llm_api.web_cache_working())


if __name__ == "__main__":
    unittest.main()
