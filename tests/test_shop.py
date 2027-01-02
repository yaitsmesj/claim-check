"""The shop, the new kinds of targets, and the files that are made by a program."""
import sys
import tempfile
import unittest
from pathlib import Path

from claim_check.runner import run_file
from claim_check.targets import BadTarget, make_target

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))


class Shop(unittest.TestCase):
    def test_claims_pass(self):
        for claim in run_file(ROOT / "projects/shop/claims.toml")["claims"]:
            self.assertEqual((claim["verdict"], claim["detail"]), ("passed", ""), claim["about"])


class Made(unittest.TestCase):
    def test_map_is_up_to_date(self):
        from make_map import make
        self.assertEqual((ROOT / "docs/map.md").read_text("utf-8"), make(), "run: python tools/make_map.py")

    def test_links_in_the_docs(self):
        import re
        for page in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("projects/**/*.md"), *ROOT.glob("examples/*.md")]:
            for link in re.findall(r"\]\(([^)#\s]+)", page.read_text("utf-8")):
                if not link.startswith(("http", "../../../issues", "../../issues")):
                    self.assertTrue((page.parent / link).exists(), f"{page.name}: {link}")

    def test_one_version_everywhere(self):
        import json
        import re
        import tomllib

        from claim_check import __version__
        self.assertEqual(tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"], __version__)
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text("utf-8"))
        self.assertEqual(plugin.get("version", __version__), __version__)
        shared = json.loads((ROOT / "plugin.json").read_text("utf-8"))  # the same plugin, for assistants other than Claude Code
        self.assertEqual(shared.pop("version"), __version__)
        self.assertEqual({key: value for key, value in shared.items() if key != "$schema"}, plugin)
        for page in [ROOT / "README.md", ROOT / "skills/claim-check/SKILL.md", *ROOT.glob("docs/*.md")]:
            for tag in re.findall(r"(?:uses: yaitsmesj/claim-check@|claim-check/archive/refs/tags/)(v[\d.]*\d)", page.read_text("utf-8")):
                self.assertEqual(tag, f"v{__version__}", page.name)

    def test_release_notes(self):
        from claim_check import __version__
        from release_notes import notes
        text = "# Changelog\n\n## 2.0\n\nTwo\nlines, [docs](docs/map.md).\n\n- one\n  item\n- [two](https://x)\n\n## 1.0\n\nOld\n"
        self.assertEqual(notes(text, "v2.0"), "Two lines, [docs](https://github.com/yaitsmesj/claim-check/blob/v2.0/docs/map.md)."
                                              "\n\n- one item\n- [two](https://x)\n")
        with self.assertRaises(SystemExit):
            notes(text, "v3.0")
        self.assertTrue(notes((ROOT / "CHANGELOG.md").read_text("utf-8"), f"v{__version__}"))

    def test_readme_for_pypi_has_no_short_links(self):
        import re

        from readme_for_pypi import full
        text = full((ROOT / "README.md").read_text("utf-8"), "v9")
        self.assertEqual(re.findall(r"\]\((?!https?://|#)[^)]*\)", text), [])
        self.assertIn("](https://raw.githubusercontent.com/yaitsmesj/claim-check/v9/docs/images/payments-fail.svg)", text)
        self.assertIn("](https://github.com/yaitsmesj/claim-check/blob/v9/docs/map.md)", text)
        self.assertIn("\npip install claimchecks\n", text)
        self.assertIn('`uv add --dev "claimchecks"`', text)
        self.assertNotIn("archive/refs/tags", text)


class StartedSite(unittest.TestCase):
    def test_start(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "starts_a_site.py").write_text(
                "def good(): return 'http://127.0.0.1:1'\ndef bad(): return 5\ndef breaks(): raise OSError('no')\n")
            sys.path.insert(0, folder)
            self.addCleanup(sys.path.remove, folder)
            self.assertEqual(make_target({"start": "python:starts_a_site:good"}).base, "http://127.0.0.1:1")
            for name in ("bad", "breaks", "missing"):
                self.assertRaises(BadTarget, make_target, {"start": f"python:starts_a_site:{name}"})


if __name__ == "__main__":
    unittest.main()
