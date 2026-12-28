"""Checks on the sheets. Run with: python -m unittest discover -s tests (Python 3.11 or newer)."""

import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
COMPONENTS = ROOT / "components"
OUTPUT = ROOT / "OutputSheets"
HELPER = COMPONENTS / "formatted_text.ftl"

FUNCTION_RE = re.compile(r"<#function formattedText\b.*?</#function>", re.DOTALL)
REPLACE_RE = re.compile(r'\?replace\(r"(?P<pattern>[^"]*)",\s*"(?P<replacement>[^"]*)",\s*"r"\)')
POLICY = (
    '<meta http-equiv="Content-Security-Policy" '
    "content=\"script-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'\" />"
)
PORTRAIT_SRC = r"""src="${pcstring('PORTRAIT')?replace("^.*[/\\\\]", "", "rs")?url('UTF-8')}" """.strip()

# What the player typed, and what the page shows.
FORMATTING = [
    ("<b>x</b>", "<b>x</b>"),
    ("<b>a <i>b</i></b>", "<b>a <i>b</i></b>"),
    ("<b>a</b> and <i>b</i>", "<b>a</b> and <i>b</i>"),
    ('<b class="x">x</b>', "&lt;b class=&quot;x&quot;&gt;x&lt;/b&gt;"),
    ("<b>open", "&lt;b&gt;open"),
    ("close</b>", "close&lt;/b&gt;"),
    ("<b>x<i>y</b>z</i>", "&lt;b&gt;x&lt;i&gt;y&lt;/b&gt;z&lt;/i&gt;"),
    ("<b>a <b>b</b>", "&lt;b&gt;a <b>b</b>"),
    ("<B>x</B>", "&lt;B&gt;x&lt;/B&gt;"),
    ("<b>one\ntwo</b>", "<p>&lt;b&gt;one</p>\n<p>two&lt;/b&gt;</p>"),
    ("<b>one[BR]two</b>", "<b>one<BR/>two</b>"),
    ("<b><i><b>x</b></i></b>", "&lt;b&gt;<i><b>x</b></i>&lt;/b&gt;"),
    ("<u>x</u>", "&lt;u&gt;x&lt;/u&gt;"),
    ("<strong>x</strong>", "&lt;strong&gt;x&lt;/strong&gt;"),
    ("<b><u>x</u></b>", "<b>&lt;u&gt;x&lt;/u&gt;</b>"),
    ('Tom & "Jo"', "Tom &amp; &quot;Jo&quot;"),
    ("&lt;b&gt;x&lt;/b&gt;", "&amp;lt;b&amp;gt;x&amp;lt;/b&amp;gt;"),
]


def load_build_script():
    spec = importlib.util.spec_from_file_location("build_sheets", ROOT / "scripts" / "build_sheets.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    return path.read_text(encoding="utf-8")


def sheets():
    return sorted(OUTPUT.rglob("*.ftl"))


def sources():
    return sorted([*TEMPLATES.rglob("*.ftl"), *COMPONENTS.rglob("*.ftl")])


def as_pcgen(text):
    """Makes a typed text ready for a page the way PCGen does for .htm.ftl sheets."""
    for character, code in (("&", "&amp;"), ('"', "&quot;"), ("'", "&#39;"), ("<", "&lt;"), (">", "&gt;")):
        text = text.replace(character, code)
    lines = text.split("\n")
    if len(lines) > 1:
        text = "\n".join(f"<p>{line}</p>" for line in lines)
    return text.replace("[BR]", "<BR/>")


class SheetTests(unittest.TestCase):
    def test_sheets_equal_the_build(self):
        build = load_build_script()
        components = build.load_components()
        templates = sorted(TEMPLATES.rglob("*.ftl"))
        self.assertEqual(
            [path.relative_to(OUTPUT) for path in sheets()],
            [path.relative_to(TEMPLATES) for path in templates],
        )
        for template in templates:
            name = template.relative_to(TEMPLATES)
            with self.subTest(sheet=name.name):
                self.assertEqual(build.expand_components(read(template), components), read(OUTPUT / name))

    def test_biography_and_description_use_formatted_text(self):
        for sheet in sheets():
            with self.subTest(sheet=sheet.name):
                text = read(sheet)
                self.assertEqual(text.count("${formattedText(pcstring('BIO'))}"), 1)
                self.assertEqual(text.count("${formattedText(pcstring('DESC'))}"), 1)
                self.assertEqual(len(re.findall(r"""pcstring\(\s*["'](BIO|DESC)\b""", text)), 2)
                self.assertNotIn("bioRaw", text)
                self.assertNotIn("descRaw", text)

    def test_every_sheet_has_the_shared_function(self):
        self.assertTrue(HELPER.is_file())
        expected = FUNCTION_RE.findall(read(HELPER))
        self.assertEqual(len(expected), 1)
        for sheet in sheets():
            with self.subTest(sheet=sheet.name):
                self.assertEqual(FUNCTION_RE.findall(read(sheet)), expected)

    def test_formatting(self):
        for sheet in sheets():
            function = FUNCTION_RE.search(read(sheet))
            self.assertIsNotNone(function, sheet.name)
            rule = REPLACE_RE.search(function.group(0))
            self.assertIsNotNone(rule, sheet.name)
            replacement = rule["replacement"].replace("$1", r"\1").replace("$2", r"\2")
            for typed, shown in FORMATTING:
                with self.subTest(sheet=sheet.name, typed=typed):
                    result = as_pcgen(typed)
                    for _ in range(2):
                        result = re.sub(rule["pattern"], replacement, result)
                    self.assertEqual(result, shown)
                    self.assert_tags_closed_per_line(result)

    def assert_tags_closed_per_line(self, html):
        for line in html.split("\n"):
            open_tags = []
            for closing, tag in re.findall(r"<(/?)([bi])>", line):
                if not closing:
                    open_tags.append(tag)
                else:
                    self.assertTrue(open_tags, line)
                    self.assertEqual(open_tags.pop(), tag, line)
            self.assertEqual(open_tags, [], line)

    def test_only_the_shared_function_changes_codes(self):
        for source in sources():
            with self.subTest(source=source.relative_to(ROOT).as_posix()):
                text = read(source)
                if source != HELPER:
                    self.assertIsNone(re.search(r"""replace\(\s*r?["']&""", text))
                for directive in ("?no_esc", "<#noescape", "<#noautoesc"):
                    self.assertNotIn(directive, text)

    def test_sheets_have_no_scripts(self):
        for source in sources():
            with self.subTest(source=source.relative_to(ROOT).as_posix()):
                text = read(source).lower()
                self.assertNotIn("<script", text)
                self.assertNotIn("javascript:", text)
                self.assertIsNone(re.search(r"\son[a-z]+\s*=", text))

    def test_policy_stands_before_the_first_value(self):
        for sheet in sheets():
            with self.subTest(sheet=sheet.name):
                text = read(sheet)
                self.assertEqual(text.count(POLICY), 1)
                self.assertLess(text.index(POLICY), text.index("${"))

    def test_portrait_uses_only_the_file_name(self):
        for sheet in sheets():
            with self.subTest(sheet=sheet.name):
                text = read(sheet)
                self.assertNotIn("file:", text)
                self.assertEqual(text.count("PORTRAIT"), 2)
                self.assertIn("<#if (pcstring('PORTRAIT') != '')>", text)
                self.assertIn(PORTRAIT_SRC, text)


if __name__ == "__main__":
    unittest.main()
