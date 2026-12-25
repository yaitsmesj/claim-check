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
