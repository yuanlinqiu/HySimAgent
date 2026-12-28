from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from backend.workbench_guide import guide_index, read_guide


ROOT = Path(__file__).resolve().parents[2]


class GuideMarkup(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.links = []
        self.anchor_ids = set()
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        values = dict(attrs)
        if tag == "a":
            self.links.append(values)
        if "id" in values:
            self.anchor_ids.add(values["id"])


class WorkbenchGuideTests(unittest.TestCase):
    def test_offline_case_with_linked_instructions(self):
        topics = guide_index()["topics"]
        self.assertEqual([item["id"] for item in topics], ["first-run", "connections", "blumenau", "workbench", "results"])
        for item in topics:
            page = read_guide(ROOT, item["id"])
            self.assertEqual(page["title"], item["title"])
            self.assertIn("h1", GuideMarkup(page["html"]).tags)
        case = GuideMarkup(read_guide(ROOT, "blumenau")["html"])
        self.assertIn("pre", case.tags)
        self.assertIn("table", case.tags)
        self.assertTrue(any(link.get("data-guide-topic") == "case-data" for link in case.links))
        target = next(link for link in case.links if link.get("data-guide-topic") == "installation")
        guide = GuideMarkup(read_guide(ROOT, "installation")["html"])
        self.assertIn("guide-heading-" + target["data-guide-anchor"], guide.anchor_ids)

    def test_only_published_topics_can_be_opened(self):
        for value in ("../README.md", "frontend/README.md", "config/harness/shared.local.toml", "/etc/passwd"):
            with self.subTest(value=value), self.assertRaises(KeyError):
                read_guide(ROOT, value)
        with TemporaryDirectory() as tmp, self.assertRaises(FileNotFoundError):
            read_guide(tmp, "connections")

    def test_authored_text_and_links_are_passive(self):
        with TemporaryDirectory() as tmp:
            doc = Path(tmp) / "frontend" / "README.md"
            doc.parent.mkdir()
            doc.write_text('# Demo\n\n<img src=x onerror=alert(1)>\n\n[bad](javascript:alert) [private](../secret.txt) [site](https://example.org/guide)\n\n```sh\n# <script>test</script>\n\nfoo | bar\n```\n', encoding="utf-8")
            page = read_guide(tmp, "workbench")
        parsed = GuideMarkup(page["html"])
        self.assertNotIn("img", parsed.tags)
        self.assertNotIn("script", parsed.tags)
        self.assertEqual([link["href"] for link in parsed.links], ["https://example.org/guide"])
        self.assertIn("secret.txt", page["html"])
        self.assertIn("# &lt;script&gt;test&lt;/script&gt;\n\nfoo | bar", page["html"])
