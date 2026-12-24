"""The Google tag sits once, first thing in <head>, in the generated page.

docs/index.html is rebuilt every week from the template in build_dashboard.py, so a
tag pasted into docs/index.html alone would vanish on the next refresh.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

import build_dashboard  # noqa: E402

LOADER = '<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-WFTKTVLQ"></script>'


class GoogleTag(unittest.TestCase):
    def pages(self):
        return {"template": build_dashboard.TEMPLATE,
                "docs/index.html": (ROOT / "docs" / "index.html").read_text()}

    def test_one_tag_right_after_head(self):
        for name, html in self.pages().items():
            with self.subTest(name):
                self.assertEqual(html.count("googletagmanager.com"), 1)
                between = html.split("<head>", 1)[1].split(LOADER, 1)[0]
                self.assertRegex(between, r"^\s*(<!--[^>]*-->)?\s*$")

    def test_charset_stays_in_first_1024_bytes(self):
        # browsers only look that far for the encoding
        for name, html in self.pages().items():
            with self.subTest(name):
                self.assertIn(b'<meta charset="UTF-8">', html.encode()[:1024])

    def test_footer_tells_visitors_about_analytics(self):
        for name, html in self.pages().items():
            with self.subTest(name):
                footer = html.split("<footer>", 1)[1].split("</footer>", 1)[0]
                self.assertEqual(footer.count('class="ft-privacy"'), 1)
                self.assertIn("Google Analytics", footer)
                self.assertIn('href="https://crashfreeindia.org/privacy-policy"', footer)


if __name__ == "__main__":
    unittest.main()
