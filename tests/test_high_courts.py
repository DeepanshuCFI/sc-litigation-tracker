"""High Court cases sit beside the Supreme Court docket without leaking into it.

22 Dec 2026: two High Court suo motu matters were added as a demo (Chhattisgarh
WPPIL 37/2024 and the Rajasthan road-and-public-safety PIL). Two things made
that harder than adding a case: Indian Kanoon titles every Chhattisgarh suo
motu PIL identically, so a title cannot pick one out; and High Courts set
deadlines as dates ("before the next date"), not periods.

Run: python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import auto_curate as ac  # noqa: E402
import build_registry as br  # noqa: E402
import refresh  # noqa: E402

GENERIC = "In The Matter Of Suo Moto Public Interest ... vs The State Of Chhattisgarh on 1 September, 2026"
SEED_Q = '"WPPIL No. 37 of 2024" doctypes:chattisgarh'
CG = {"id": "cg-hc-wppil-37-2024", "court": "High Court of Chhattisgarh",
      "match": ["in the matter of suo moto public interest"],
      "match_source": "Chattisgarh High Court", "match_query": "WPPIL No. 37 of 2024"}
PHALODI = {"id": "phalodi-smwpc-9-2025", "match": ["in re: phalodi accident"]}


def doc(title=GENERIC, source="Chattisgarh High Court", queries=(SEED_Q,), date="2026-09-01"):
    return {"tid": 1, "title": title, "publishdate": date, "docsource": source,
            "queries": list(queries)}


class Matching(unittest.TestCase):
    def test_the_case_number_query_picks_the_case_out_of_identical_titles(self):
        self.assertTrue(br.doc_matches(CG, doc()))
        # another Chhattisgarh suo motu PIL: same title, found by some other query
        self.assertFalse(br.doc_matches(CG, doc(queries=['"stray cattle" doctypes:chattisgarh'])))

    def test_a_tagged_matter_heard_with_it_stays_out(self):
        tagged = doc(title="Rajesh Kumar Mishra (Petitioner In ... vs Union Of India on 18 September, 2024")
        self.assertFalse(br.doc_matches(CG, tagged))

    def test_a_high_court_document_cannot_land_on_a_supreme_court_timeline(self):
        look_alike = doc(title="In Re: Phalodi Accident vs State on 1 September, 2026",
                         source="Rajasthan High Court", queries=[])
        self.assertFalse(br.doc_matches(PHALODI, look_alike))
        self.assertTrue(br.doc_matches(PHALODI, {**look_alike, "docsource": "Supreme Court - Daily Orders"}))

    def test_a_supreme_court_document_cannot_land_on_a_high_court_timeline(self):
        self.assertFalse(br.doc_matches(CG, doc(source="Supreme Court of India")))

    def test_candidates_are_never_claimed_by_a_high_court_pattern(self):
        # owning_case screens Supreme Court candidates before they are classified
        curation = {"tracked_cases": [CG, PHALODI]}
        self.assertEqual(ac.owning_case(curation, GENERIC, "2026-09-01"), "")
        self.assertEqual(ac.owning_case(curation, "In Re: Phalodi Accident vs NHAI", "2026-09-01"),
                         "phalodi-smwpc-9-2025")


class Refresh(unittest.TestCase):
    def test_a_high_court_query_is_searched_once_not_twice(self):
        qs = refresh.all_queries()
        self.assertEqual(qs.count(SEED_Q), 1)
        # Supreme Court queries still run against judgments and daily orders
        self.assertIn('"Rajaseekaran" doctypes:supremecourt', qs)
        self.assertIn('"Rajaseekaran" doctypes:scorders', qs)


class Deadlines(unittest.TestCase):
    def test_a_date_the_court_fixed_is_the_deadline(self):
        self.assertEqual(ac.compute_due("2026-09-01", "by 9 October 2026"), "2026-10-09")
        self.assertEqual(ac.compute_due("2026-09-01", "by 09.10.2026"), "2026-10-09")
        self.assertEqual(ac.compute_due(
            "2026-11-26", "before the next date of hearing (5th January, 2027)"), "2027-01-05")

    def test_a_period_is_still_counted_from_the_order(self):
        self.assertEqual(ac.compute_due("2026-04-13", "60 days"), "2026-06-12")
        self.assertEqual(ac.compute_due("2026-04-13", "three months from 13 April 2026"), "2026-07-13")
        self.assertIsNone(ac.compute_due("2026-04-13", "recurring"))
        self.assertIsNone(ac.compute_due("2026-04-13", "by 31 February 2026"))   # not a date


class Prompts(unittest.TestCase):
    def test_only_high_court_orders_get_the_next_date_rule(self):
        self.assertNotIn("HIGH COURT ORDERS", ac.dir_system_for(""))
        self.assertNotIn("HIGH COURT ORDERS", ac.dir_system_for("Supreme Court of India"))
        hc = ac.dir_system_for("High Court of Chhattisgarh")
        self.assertIn("HIGH COURT ORDERS", hc)
        self.assertIn("High Court of Chhattisgarh (an Indian High Court)", hc)

    def test_the_gist_prompt_names_the_court(self):
        self.assertIn("Supreme Court of India orders", ac.gist_system_for(""))
        self.assertIn("Rajasthan High Court (an Indian High Court) orders",
                      ac.gist_system_for("Rajasthan High Court"))


class Timeline(unittest.TestCase):
    def test_a_hand_added_high_court_order_is_credited_to_its_court(self):
        spec = {"id": "raj", "court": "Rajasthan High Court", "match": ["x"],
                "manual_orders": [{"date": "2025-11-04", "link": "https://example.org/o.pdf"}]}
        order = br.build_timeline(spec, {}, {})[0]
        self.assertEqual((order["source"], order["manual"]), ("Rajasthan High Court", True))


if __name__ == "__main__":
    unittest.main()
