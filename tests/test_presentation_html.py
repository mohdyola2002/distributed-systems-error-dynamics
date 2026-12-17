from html.parser import HTMLParser
from pathlib import Path
import unittest


class SlideParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.slide_count = 0
        self.headings = []
        self._in_heading = False
        self._heading_text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section" and "slide" in attrs.get("class", "").split():
            self.slide_count += 1
        if tag in {"h1", "h2"}:
            self._in_heading = True
            self._heading_text = []

    def handle_data(self, data):
        if self._in_heading:
            self._heading_text.append(data)

    def handle_endtag(self, tag):
        if tag in {"h1", "h2"} and self._in_heading:
            self.headings.append("".join(self._heading_text).strip())
            self._in_heading = False


class PresentationHTMLTests(unittest.TestCase):
    def test_deck_has_eight_slides_and_core_findings(self):
        html = (Path(__file__).resolve().parents[1] / "results/presentation.html").read_text(encoding="utf-8")
        parser = SlideParser()
        parser.feed(html)
        self.assertEqual(parser.slide_count, 8)
        self.assertEqual(len(parser.headings), 8)
        self.assertEqual(parser.headings[0], "A Multi-Agent Data-Driven Approach to Software Architecture Recommendation and Architecture-Specific Failure Risk Analysis")
        self.assertIn("Abstain from a best-architecture ranking", parser.headings)
        self.assertIn("A simple error-rate rule perfectly separates the severe labels", parser.headings)
        self.assertIn("0.530", html)
        self.assertIn("1,253 / 1,253", html)
        self.assertIn("window.print()", html)


if __name__ == "__main__":
    unittest.main()
