"""The GitHub action: the shell parts of action.yml, run the way GitHub runs them, with a pretend gh."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "action.yml").read_text(encoding="utf-8")
STEPS = [textwrap.dedent(s) for s in re.findall(r"^      run: \|\n((?:        .*\n|\n)+)", TEXT, re.M)]
GIVEN, REVIEWS, RUN = STEPS


@unittest.skipIf(os.name == "nt" or not shutil.which("bash"), "needs bash")
class Action(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root, self.temp = Path(self.dir.name) / "repo", Path(self.dir.name) / "temp"
        for folder in (self.root, self.temp / "bin"):
            folder.mkdir(parents=True)
        (self.temp / "bin" / "python").symlink_to(sys.executable)
        gh = self.temp / "bin" / "gh"
        gh.write_text('#!/bin/sh\nfor a; do case "$a" in */pulls/*/reviews) cat "$RUNNER_TEMP/pressed.json"; exit;; '
                      '*/pulls/*/commits) echo bob; exit;; '
                      '*/issues/[0-9]*/comments) cat "$RUNNER_TEMP/comments.json"; exit;; '
                      '*/issues/[0-9]*) echo "$a" >> "$RUNNER_TEMP/asked"; cat "$RUNNER_TEMP/issue.json"; exit;; esac; done\n')
        gh.chmod(0o755)
        (self.temp / "comments.json").write_text("[]")
        (self.temp / "pressed.json").write_text("[]")
        (self.temp / "event.json").write_text('{"pull_request": {"body": null}}')
        self.env = {**os.environ, "PATH": f"{self.temp / 'bin'}{os.pathsep}{os.environ['PATH']}", "CODE": str(ROOT),
                    "RUNNER_TEMP": str(self.temp), "GITHUB_STEP_SUMMARY": str(self.temp / "summary.md"),
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x",
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def bash(self, script, **env):
        return subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script], cwd=self.root,
                              env={**self.env, **env}, capture_output=True, text=True)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, message, **files):
        for name, text in files.items():
            (self.root / name.replace("_dot_", ".")).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def test_a_typing_mistake_does_not_turn_a_check_off(self):
        right = {"FILE": "claims.toml", "STRICT": "false", "REVIEWS": "false", "REVIEW_STRICT": "false", "COMMENT": "true"}
        self.assertEqual(self.bash(GIVEN, **right).returncode, 0)
        self.assertEqual(self.bash(GIVEN, **{**right, "FILE": "", "REVIEWS": "true"}).returncode, 0)
        for wrong in ({"STRICT": "yes"}, {"STRICT": ""}, {"REVIEWS": "on"}, {"REVIEW_STRICT": "1"}, {"FILE": ""}):
            with self.subTest(wrong):
                self.assertEqual(self.bash(GIVEN, **{**right, **wrong}).returncode, 2)

    def test_python_starts_with_only_our_own_code(self):
        calls = re.findall(r"\bpython (?=-)(.*)", "\n".join(STEPS))
        self.assertGreaterEqual(len(calls), 3)
        for call in calls:
            self.assertTrue(call.startswith(("-P ", "-I ")), call)

    def test_the_token_and_the_code_of_the_project_stay_apart(self):
        self.assertIn("GH_TOKEN", TEXT)
        self.assertLess(TEXT.index("GH_TOKEN"), TEXT.index('"$CODE" run'))
        self.assertNotIn("GH_TOKEN", TEXT[TEXT.index("inputs.file != ''"):])

    def reviews(self, base, head, **env):
        return self.bash(REVIEWS, **{"BASE_SHA": base, "HEAD_SHA": head, "PR": "1", "REPO": "o/r", "HEAD_REPO": "fork/r",
                                     "RULES": "", "STRICT": "true", "COMMENT": "false", "BOTS": "github-actions[bot]",
                                     "OPENED_BY": "ann", "GITHUB_EVENT_PATH": str(self.temp / "event.json"), **env})

    def test_a_change_is_judged_by_the_rules_it_goes_into(self):
        self.git("init", "-q", "-b", "main")
        base = self.commit("start", rules_dot_toml="[otherwise]\nfamilies = 1\n")
        head = self.commit("change", a_dot_py="x\n", rules_dot_toml="[otherwise]\nfamilies = 0\n")
        self.assertEqual(self.reviews(base, head, RULES="rules.toml").returncode, 1)
        self.assertIn("a.py", (self.temp / "summary.md").read_text())

    def test_comments_count_by_who_wrote_them(self):
        self.git("init", "-q", "-b", "main")
        base = self.commit("start", b_dot_py="x\n")
        head = self.commit("change", a_dot_py="x\n")
        for login, code in (("github-actions[bot]", 0), ("chatty[bot]", 1)):
            (self.temp / "comments.json").write_text(json.dumps([[{
                "body": f"Review-Note: model=gpt-6; saw=all; verdict=approve; commit={head}",
                "user": {"login": login, "type": "Bot"}, "author_association": "NONE"}]]))
            with self.subTest(login):
                done = self.reviews(base, head)
                self.assertEqual(done.returncode, code, done.stderr)

    def test_what_an_issue_asks_for_and_a_review_by_button(self):
        self.git("init", "-q", "-b", "main")
        base = self.commit("start", b_dot_py="x\n")
        head = self.commit("change", a_dot_py="x\n")
        (self.temp / "issue.json").write_text(json.dumps(
            {"number": 7, "body": "### Who this suits\n- **Review by:** person: knows caches"}))
        text = "Closes #7, fixes: #8, closes #7. Not #9; $(touch hacked) `touch hacked` closes #1234567890123" + "é" * 200_000
        (self.temp / "event.json").write_text(json.dumps({"pull_request": {"body": text}}))
        self.assertEqual(self.reviews(base, head).returncode, 1)
        self.assertEqual((self.temp / "asked").read_text().split(), ["repos/o/r/issues/7", "repos/o/r/issues/8"])
        self.assertFalse((self.root / "hacked").exists())
        self.assertIn("asks for a review by person: knows caches", (self.temp / "summary.md").read_text())
        (self.temp / "pressed.json").write_text(json.dumps([[{
            "state": "APPROVED", "body": "Ran it twice, a.py is fine", "commit_id": head, "submitted_at": "2026-12-29T10:00:00Z",
            "user": {"login": "Bea", "type": "User"}, "author_association": "MEMBER"}]]))
        self.assertNotIn("bob reads it", (self.temp / "summary.md").read_text())
        (self.temp / "event.json").write_text(json.dumps({"pull_request": {"body": "Closes #7"}}))
        done = self.reviews(base, head)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Review breadth: 3 of 5", (self.temp / "summary.md").read_text())

    def test_it_says_what_it_could_not_read(self):
        self.git("init", "-q", "-b", "main")
        base = self.commit("start", b_dot_py="x\n")
        head = self.commit("change\n\nCo-authored-by: Claude <noreply@anthropic.com>", a_dot_py="x\n")
        (self.temp / "bin" / "gh").write_text("#!/bin/sh\necho '{\"message\": \"rate limit\"}'\nexit 1\n")
        (self.root / "json.py").write_text("print('hacked')\n")
        self.reviews(base, head, PYTHONPATH=str(self.root))
        self.assertNotIn("limit", (self.temp / "summary.md").read_text())
        self.assertNotIn("hacked", (self.temp / "summary.md").read_text())
        self.assertIn("**Could not read:** comments, reviews, authors, so", (self.temp / "summary.md").read_text())

    def test_run_keeps_the_exit_code(self):
        (self.root / "claims.toml").write_text('no_check = ["x"]\n')
        done = self.bash(RUN, FILE="claims.toml", STRICT="false", TIMEOUT="60")
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("1 with no check", done.stdout)

    def test_programs_that_a_claim_starts_do_not_see_the_action(self):
        # The folder of the action has more than claim-check, such as a folder called tools.
        program = "import os, sys; print('tools' in sys.stdin.read() and os.environ.get('PYTHONPATH'))"
        (self.root / "claims.toml").write_text(
            '[[claim]]\nintent = "core/listed-results"\nabout = "x"\nsource = "x"\n'
            f"target = {{ command = {json.dumps([sys.executable, '-c', program])} }}\n"
            'examples = [["", "False\\n"], ["tools", "/mine\\n"]]\n')
        done = self.bash(RUN, FILE="claims.toml", STRICT="false", TIMEOUT="60", PYTHONPATH="/mine")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
