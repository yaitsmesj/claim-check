"""The files that GitHub runs: outside code is locked, so a hijacked update can't slip in."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))


class LockedTools(unittest.TestCase):
    def test_outside_actions_are_locked_to_a_commit(self):
        self.assertTrue(WORKFLOWS)
        for file in [*WORKFLOWS, ROOT / "action.yml"]:
            for used in re.findall(r"^[\s-]*uses:\s*(.+?)\s*$", file.read_text(encoding="utf-8"), re.M):
                if used.startswith("./"):
                    continue
                with self.subTest(file=file.name, used=used):  # the version in the comment is what Dependabot updates
                    self.assertRegex(used, r"^[\w./-]+@[0-9a-f]{40} # v\d+(\.\d+)+$")

    def test_only_one_job_can_publish_and_it_runs_no_code_of_ours(self):
        can = [file.name for file in WORKFLOWS if "gh-action-pypi-publish" in file.read_text(encoding="utf-8")]
        self.assertEqual(can, ["pypi.yml"])
        rest, publish = (ROOT / ".github/workflows/pypi.yml").read_text(encoding="utf-8").split("\n  publish:\n")
        self.assertNotIn("id-token", rest)
        self.assertIn("environment: pypi", publish)
        self.assertNotIn("run:", publish)

    def test_build_tools_are_locked_to_a_file(self):
        lines = (ROOT / ".github" / "build-tools.txt").read_text(encoding="utf-8").replace("\\\n", " ").splitlines()
        for line in lines:
            if line and not line.startswith("#"):
                self.assertRegex(line, r"^[\w-]+==[\d.]+\s+--hash=sha256:[0-9a-f]{64}")


if __name__ == "__main__":
    unittest.main()
