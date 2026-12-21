"""An order read from the Supreme Court's own site can be added by hand.

21 Dec 2026: the Rajaseekaran order of 16 December (three months for States to
notify rules under Sections 138(1A) and 210-D) was on sci.gov.in and in the
press, but not yet on Indian Kanoon, the tracker's only source. `manual_orders`
in curation.json fills that gap until Indian Kanoon publishes the order.

Run: python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import auto_curate as ac  # noqa: E402
import build_registry as br  # noqa: E402

SCI = "https://api.sci.gov.in/supremecourt/2012/20376/order_16-Dec-2026.pdf"
SPEC = {
    "id": "case-a", "match": ["case a"],
    "manual_orders": [{"date": "2026-12-16", "link": SCI, "source": "Supreme Court of India website"}],
    "order_notes": {"2026-12-16": {"gist": "Three months to notify rules.", "significance": "major"}},
}
IK = {"2026-12-02": {"tid": 102, "publishdate": "2026-12-02"}}


class Timeline(unittest.TestCase):
    def test_hand_added_order_joins_the_timeline_with_the_court_link(self):
        orders = br.build_timeline(SPEC, IK, {})
        self.assertEqual([o["date"] for o in orders], ["2026-12-02", "2026-12-16"])
        last = orders[-1]
        self.assertEqual((last["link"], last["tid"], last["manual"]), (SCI, None, True))
        self.assertEqual((last["gist"], last["significance"]), ("Three months to notify rules.", "major"))

    def test_indian_kanoon_copy_replaces_it_without_adding_an_order(self):
        before = br.build_timeline(SPEC, IK, {})
        after = br.build_timeline(SPEC, {**IK, "2026-12-16": {"tid": 555, "publishdate": "2026-12-16"}}, {})
        self.assertEqual(len(after), len(before))          # so refresh.py sees no "new" order
        last = after[-1]
        self.assertEqual((last["tid"], last["link"]), (555, "https://indiankanoon.org/doc/555/"))
        self.assertNotIn("manual", last)
        self.assertEqual(last["gist"], "Three months to notify rules.")   # hand-written summary kept

    def test_a_case_without_hand_added_orders_is_unchanged(self):
        orders = br.build_timeline({"id": "case-b", "match": ["b"]}, IK, {})
        self.assertEqual(orders, [{"date": "2026-12-02", "tid": 102, "link": "https://indiankanoon.org/doc/102/",
                                   "gist": "", "significance": "routine"}])


class Queue(unittest.TestCase):
    def test_a_hand_added_order_is_never_queued_for_fetching(self):
        """A new Indian Kanoon order older than the hand-added one must be the one queued."""
        case = {"id": "case-a", "orders": [
            {"date": "2026-12-02", "tid": 102},
            {"date": "2026-12-04", "tid": 104},
            {"date": "2026-12-16", "tid": None, "manual": True},
        ]}
        pending = {"candidates": [], "orders": []}
        report = {"refresh_date": "2026-12-22", "cases_with_new_orders": ["case-a"],
                  "new_order_counts": {"case-a": 1}, "new_unassigned_candidates": []}
        ac.enqueue_report(pending, report, {"case-a": case})
        self.assertEqual([o["tid"] for o in pending["orders"]], [104])


if __name__ == "__main__":
    unittest.main()
