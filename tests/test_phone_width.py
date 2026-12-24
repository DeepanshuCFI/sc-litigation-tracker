"""Nothing in the page's styles may force it wider than a phone screen.

The narrowest phone we support is 320px, which leaves 272px between the page
margins. A card grid with a larger fixed minimum, or a court name that may not
wrap, makes the whole page scroll sideways.
"""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

import build_dashboard  # noqa: E402

ROOM = 320 - 2 * 24


class PhoneWidth(unittest.TestCase):
    def pages(self):
        return {"template": build_dashboard.TEMPLATE,
                "docs/index.html": (ROOT / "docs" / "index.html").read_text()}

    def test_card_grids_fit(self):
        for name, html in self.pages().items():
            with self.subTest(name):
                fixed = [int(n) for n in re.findall(r"repeat\(auto-fi[tl]l?,minmax\((\d+)px", html)]
                self.assertTrue(fixed)
                self.assertEqual([n for n in fixed if n > ROOM], [])

    def test_court_name_can_wrap(self):
        for name, html in self.pages().items():
            with self.subTest(name):
                rule = re.search(r"\.chip-court\{[^}]*\}", html).group()
                self.assertNotIn("nowrap", rule)

    def test_timeline_text_can_shrink(self):
        for name, html in self.pages().items():
            with self.subTest(name):
                self.assertIn("min-width:0", re.search(r"\.trow \.tbody\{[^}]*\}", html).group())

    def test_menu_strip_and_header_menu_swap_at_the_same_width(self):
        # if these drift apart, some width shows both menus, or neither
        for name, html in self.pages().items():
            with self.subTest(name):
                strip = re.search(r"@media\(max-width:(\d+)px\)\{\s*\.jumpnav\{display:block", html)
                header = re.search(r"@media\(max-width:(\d+)px\)\{[^@]*\.hd-nav\{display:none\}", html)
                self.assertEqual(strip.group(1), "1023")
                self.assertEqual(header.group(1), "1023")


if __name__ == "__main__":
    unittest.main()
