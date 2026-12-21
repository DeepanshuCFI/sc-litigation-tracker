"""A new case must be matched on a name that identifies that one case.

15 Dec 2026: the classifier tracked 'The Oriental Insurance Co. Ltd vs Tuni
Pati' (SLP (C) 5582/2023) and proposed the pattern 'oriental insurance'. The
old check only asked that the pattern be in the title and 8+ characters long,
so the live page showed 23 orders on that case, 22 of them unrelated appeals
going back to 2000. The opening order's hearing date (11.02.2027) and its
two-week deadline were also never recorded, because only cases that already
existed went through the gist and ledger step.

Run: python3 -m unittest discover -s tests -v
"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import auto_curate as ac  # noqa: E402
from test_pending_queue import Calls, Fixture, read, write  # noqa: E402

TUNI = "The Oriental Insurance Co. Ltd vs Tuni Pati on 10 December, 2026"
INDEX = [ac.norm_title(t) for t in [
    TUNI,
    "Oriental Insurance Co. Ltd vs Cheruvakkara Nafeessu on 14 December, 2000",
    "Kirti vs Oriental Insurance Company Limited on 5 January, 2021",
    "The Oriental Insurance Co. Ltd vs Durg Roadways Private Limited on 14 July, 2026",
    "Sunita Rani vs Oriental Insurance Co. Ltd on 2 March, 2019",
    "Ram Kumar vs State Of Haryana on 1 May, 2015",
    "Ram Kumar vs Delhi Transport Corporation on 3 June, 2018",
    "Ram Kumar vs Union Of India on 9 September, 2020",
    "Ram Kumar vs Sita Devi on 4 April, 2022",
    "Ram Kumar vs Mohan Lal on 7 July, 2026",
    "S. Rajaseekaran vs Union Of India And Ors on 20 November, 2026",
]]


class SafeMatchPattern(unittest.TestCase):
    def test_the_insurer_is_rejected_and_the_claimant_is_used(self):
        pattern, rejected = ac.safe_match_pattern("oriental insurance", TUNI, INDEX)
        self.assertEqual(pattern, "tuni pati")
        self.assertEqual([r for r, _ in rejected], ["oriental insurance", "the oriental insurance co ltd"])

    def test_the_insurer_is_rejected_even_with_an_empty_index(self):
        self.assertEqual(ac.safe_match_pattern("oriental insurance", TUNI, [])[0], "tuni pati")

    def test_a_petitioner_that_identifies_one_case_is_kept(self):
        title = "S. Rajaseekaran vs Union Of India And Ors on 20 November, 2026"
        self.assertEqual(ac.safe_match_pattern("rajaseekaran", title, INDEX), ("rajaseekaran", []))

    def test_union_of_india_is_never_the_pattern(self):
        title = "Savelife Foundation vs Union Of India on 11 December, 2026"
        self.assertEqual(ac.safe_match_pattern("union of india", title, INDEX)[0], "savelife foundation")

    def test_a_name_seen_in_many_different_cases_is_rejected_by_count(self):
        title = "Ram Kumar vs Mohan Lal on 7 July, 2026"
        pattern, rejected = ac.safe_match_pattern("ram kumar", title, INDEX)
        self.assertEqual(pattern, "mohan lal")
        self.assertIn("5 different case titles", rejected[0][1])

    def test_two_repeat_litigants_fall_back_to_the_whole_title(self):
        title = "National Insurance Company Limited vs State Of Kerala on 1 December, 2026"
        self.assertEqual(ac.safe_match_pattern("national insurance", title, INDEX)[0],
                         "national insurance company limited vs state of kerala")

    def test_a_pattern_that_is_not_in_the_title_is_ignored(self):
        self.assertEqual(ac.safe_match_pattern("made up name", TUNI, INDEX)[0], "tuni pati")

    def test_the_chosen_pattern_matches_only_its_own_case(self):
        pattern, _ = ac.safe_match_pattern("oriental insurance", TUNI, INDEX)
        self.assertEqual([t for t in INDEX if pattern in t], ["the oriental insurance co ltd vs tuni pati"])


class TrackingCalls(Calls):
    """Classifier tracks the candidate with the bad pattern; the order fixes a
    hearing date and one two-week deadline."""

    def __call__(self, system, user, schema):
        if schema is ac.CLASSIFY_SCHEMA and self.mode == "ok":
            self.seen.append(user.splitlines()[0])
            return {"action": "track", "reason": "systemic", "title": "The Oriental Insurance Co. Ltd. vs Tuni Pati & Ors.",
                    "case_number": "SLP (C) No. 5582/2023", "case_type": "SLP", "status": "monitoring",
                    "filed_year": 2023, "themes": [], "topics": ["insurance"], "precedent_topic": "",
                    "why_it_matters": "w", "gist": "classifier gist", "match_pattern": "oriental insurance"}
        if schema is ac.GIST_SCHEMA and self.mode == "ok":
            self.seen.append(user.splitlines()[0])
            return {"gist": "SITs to be headed by an IG.", "significance": "major",
                    "latest_development": "2026-12-10: SITs to be headed by an IG.",
                    "next_listing": "11 February 2027"}
        if schema is ac.DIRECTIONS_SCHEMA and self.mode == "ok":
            return {"directions": [{"directive": "SIT to be headed by an officer not below IG.",
                                    "authority": "States / UTs", "granted": "two weeks",
                                    "theme": "enforcement"}]}
        return super().__call__(system, user, schema)


class NewCaseTest(unittest.TestCase):
    """End to end through main(), with the classifier proposing the bad pattern."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fx = Fixture(tmp.name)
        root = self.fx.root
        write(root / "data" / "raw" / "_index.json", {str(i): {"title": t} for i, t in enumerate(INDEX)})
        write(root / "data" / "refresh_report.json", {
            "refresh_date": "2026-12-15", "cases_with_new_orders": [], "new_order_counts": {},
            "new_unassigned_candidates": [{"tid": 193261850, "date": "2026-12-10", "title": TUNI, "headline": ""}]})
        self.fetched = []
        ac.LLM_DOWN["reason"] = None
        with mock.patch.object(ac, "ROOT", root), \
             mock.patch.object(ac, "CURATION_PATH", root / "pipeline" / "curation.json"), \
             mock.patch.object(ac, "doc_text", lambda tid, limit=24000: self.fetched.append(tid) or f"text of {tid}"), \
             mock.patch.object(ac, "ask", TrackingCalls("ok")), \
             mock.patch.object(ac.subprocess, "run", lambda *a, **k: None), \
             mock.patch("builtins.print"):
            ac.main()
        self.new = read(root / "pipeline" / "curation.json")["tracked_cases"][-1]
        self.directions = read(root / "pipeline" / "directions.json")["directions"]

    def test_new_case_is_matched_on_the_claimant_and_the_override_is_logged(self):
        self.assertEqual(self.new["match"], ["tuni pati"])
        self.assertEqual(self.new["id"], "tuni-pati-2026")
        self.assertEqual(self.fx.log["match_pattern_overrides"][0]["used"], "tuni pati")

    def test_opening_order_gets_its_hearing_date_and_its_deadline(self):
        self.assertEqual(self.new["next_listing"], "11 February 2027 (per order of 2026-12-10)")
        self.assertEqual([(d["case_id"], d["due"], d["order_tid"]) for d in self.directions],
                         [("tuni-pati-2026", "2026-12-24", 193261850)])
        self.assertEqual(self.fx.queue["orders"], [])

    def test_opening_order_is_fetched_from_indian_kanoon_only_once(self):
        self.assertEqual(self.fetched, [193261850])


if __name__ == "__main__":
    unittest.main()
