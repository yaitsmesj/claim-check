"""Review notes: reading them, writing them, and finding the gaps in the reviews of a change."""
import contextlib
import io
import json
import os
import random
import string
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from claim_check import reviews
from claim_check.cli import main
from claim_check.reviews import Change, Found, Note, NoteError, find_notes, format_note, parse_note, score

ROOT = Path(__file__).resolve().parent.parent


def note(**kw):
    kw.setdefault("saw", ("all",))
    kw.setdefault("verdict", "approve")
    return Note(**kw)


def found(text, source="commit abc"):
    return Found(parse_note(text), source)


class Fake(reviews.History):
    """Two commits: aaaaaaa1 then bbbbbbb2. src/auth.py changed after the first. abcdef01 and abcdef02 share a start."""
    order = ["aaaaaaa1", "abcdef01", "abcdef02", "bbbbbbb2"]

    def resolve(self, commit):
        return [c for c in self.order if c.startswith(commit)]

    def position(self, commit):
        return self.order.index(commit)

    def changed_after(self, commit):
        return {"src/auth.py"} if commit == "aaaaaaa1" else set()


class Reading(unittest.TestCase):
    def test_examples_from_the_docs(self):
        self.assertEqual(parse_note("Review-Note: family=anthropic; model=claude-opus-5; saw=all; verdict=approve"),
                         note(family="anthropic", model="claude-opus-5"))
        self.assertEqual(parse_note("family=openai; model=gpt-6; saw=src/auth.py,src/login.py; verdict=changes"),
                         note(family="openai", model="gpt-6", saw=("src/auth.py", "src/login.py"), verdict="changes"))
        self.assertEqual(parse_note("Review-Note: family=human; reviewer=ann; saw=all; verdict=approve").who, "ann (person)")

    def test_forgiving_where_it_is_safe(self):
        n = parse_note("  review-note :  model=Claude-Sonnet-5 ; saw= ./a.py , b.py ;VERDICT=Comment; ticket=12 ;")
        self.assertEqual(n, note(family="anthropic", model="Claude-Sonnet-5", saw=("a.py", "b.py"), verdict="comment",
                                 extra=(("ticket", "12"),)))

    def test_families_not_versions(self):
        self.assertEqual(parse_note("model=claude-opus-4; saw=all; verdict=approve").who,
                         parse_note("model=claude-haiku-5; saw=all; verdict=approve").who)
        for model, family in {"gpt-4o": "openai", "o3-mini": "openai", "gemini-2.5-pro": "google",
                              "us.anthropic.claude-3-5": "anthropic", "openai/gpt-5": "openai", "llama3": "meta",
                              "my-model": "", "omni": ""}.items():
            self.assertEqual(reviews.maker(model), family, model)

    def test_refused(self):
        for text, wanted in {
            "saw=all; verdict=approve": "family is missing",
            "model=my-model; saw=all; verdict=approve": "family is missing",
            "family=openai; model=claude-opus-5; saw=all; verdict=approve": "made by anthropic, not openai",
            "family=human; saw=all; verdict=approve": "needs reviewer",
            "family=Open AI; saw=all; verdict=approve": "short name",
            "family=openai; verdict=approve": "saw is missing",
            "family=openai; saw=all,a.py; verdict=approve": "saw is all, or",
            "family=openai; saw=a.py,,b.py; verdict=approve": "saw is all, or",
            "family=openai; saw=all; verdict=lgtm": "verdict must be",
            "family=openai; saw=all": "verdict must be",
            "family=openai; saw=all; verdict=approve; commit=xyz123": "commit must be",
            "family=openai; family=google; saw=all; verdict=approve": "given twice",
            "family=openai; saw=all; verdict=approve; note": "field=value",
            "family=; saw=all; verdict=approve": "has no value",
            "family=openai; saw=all;\nverdict=approve": "one line",
        }.items():
            with self.subTest(text):
                with self.assertRaisesRegex(NoteError, wanted):
                    parse_note(text)

    def test_odd_text_never_crashes(self):
        rng = random.Random(1)
        letters = string.printable + "=;,é\u2028"
        for _ in range(3000):
            text = "".join(rng.choice(letters) for _ in range(rng.randint(0, 60)))
            if rng.random() < 0.5:
                text = "Review-Note: family=openai; " + text
            try:
                parse_note(text)
            except NoteError:
                pass

    def test_a_long_line_is_read_quickly(self):
        started = time.monotonic()
        find_notes("Review-Note: a" + " " * 200_000 + "b", "x")
        self.assertLess(time.monotonic() - started, 5)

    def test_notes_in_a_message(self):
        message = ("Fix the refund\n\nSome text. Review-Note: in the middle is not a note.\n\n"
                   "Review-Note: family=google; model=gemini-3; saw=all; verdict=approve\n"
                   "REVIEW-NOTE: family=openai; saw=all; verdict=maybe\n"
                   "Co-authored-by: Claude <noreply@anthropic.com>\n")
        notes, problems = find_notes(message, "commit 1234567", "1234567abc")
        self.assertEqual([f.note.family for f in notes], ["google"])
        self.assertEqual(notes[0].note.commit, "1234567abc")
        self.assertEqual(len(problems), 1)
        self.assertIn("commit 1234567: verdict", problems[0])


class Writing(unittest.TestCase):
    def test_round_trip(self):
        rng = random.Random(2)
        families = ["anthropic", "openai", "google", "meta", "x.y-z_1"]
        for _ in range(500):
            family = rng.choice(families + ["human"])
            n = Note(family, tuple(rng.sample(["a.py", "src/b c.py", "docs/", "**/*.md", "é.txt"], rng.randint(1, 3)))
                     if rng.random() < 0.7 else ("all",), rng.choice(reviews.VERDICTS),
                     model=rng.choice(["", "my-model-1", "x=y"]), reviewer="ann" if family == "human" else "",
                     commit=rng.choice(["", "abcdef0", "0" * 64]), extra=tuple(sorted({("run", "12"), ("tool", "bot")})))
            self.assertEqual(parse_note(format_note(n)), n)

    def test_refuses_what_it_cant_write(self):
        for n in [note(family="openai", model="a;b"), note(family="openai", saw=("a,b",)), note(family="human"),
                  note(family="openai", verdict="Approve"), note(family="openai", saw=("./a.py",)),
                  note(family="openai", model=" x")]:
            with self.subTest(n), self.assertRaises(NoteError):
                format_note(n)

    def test_command(self):
        code, out, _ = call("note", "--model", "gpt-6", "--saw", "a.py, b.py", "--verdict", "changes")
        self.assertEqual((code, out), (0, "Review-Note: family=openai; model=gpt-6; saw=a.py,b.py; verdict=changes\n"))
        code, _, err = call("note", "--family", "human", "--verdict", "approve")
        self.assertEqual(code, 2)
        self.assertIn("needs reviewer", err)


class Patterns(unittest.TestCase):
    def test_glob(self):
        for pattern, yes, no in [
            ("**/*auth*", ["auth.py", "src/auth.py", "a/b/oauth_test.go", "SRC/AUTH.PY"], ["authors/x.md"]),
            ("docs/**", ["docs/a.md", "docs/x/y.md"], ["src/docs.py", "docs"]),
            ("docs/", ["docs/a.md"], ["xdocs/a.md"]),
            ("*.py", ["a.py"], ["src/a.py"]),
            ("src/?.py", ["src/a.py"], ["src/ab.py", "src//.py"]),
            ("a.b+(c)", ["a.b+(c)"], ["aXb+(c)"]),
        ]:
            for path in yes:
                self.assertTrue(reviews.matches(path, (pattern,)), (pattern, path))
            for path in no:
                self.assertFalse(reviews.matches(path, (pattern,)), (pattern, path))


class Scoring(unittest.TestCase):
    changes = [Change("src/auth.py", 40), Change("src/cart.py", 10), Change("docs/how.md", 5)]

    def gaps(self, *notes, history=None, changes=None):
        return score(changes or self.changes, list(notes), history=history).to_dict()["gaps"]

    def test_no_notes(self):
        d = score(self.changes, []).to_dict()
        self.assertEqual(d["gaps"][0], "No review notes.")
        self.assertEqual(d["independence"], 0)
        self.assertEqual(d["coverage"], {"files": 0, "of_files": 3, "lines": 0, "of_lines": 55})

    def test_high_risk_wants_two_families(self):
        self.assertEqual(self.gaps(found("model=claude-opus-5; saw=all; verdict=approve")),
                         ["src/auth.py is high risk and wants 2 independent reviewers; seen by 1: anthropic."])
        self.assertEqual(self.gaps(found("model=claude-opus-5; saw=all; verdict=approve"),
                                   found("model=gpt-6; saw=src/; verdict=approve")), [])

    def test_two_versions_are_one_family(self):
        self.assertEqual(len(self.gaps(found("model=claude-opus-5; saw=all; verdict=approve"),
                                       found("model=claude-sonnet-5; saw=all; verdict=approve"))), 1)

    def test_two_people_are_two(self):
        self.assertEqual(self.gaps(found("family=human; reviewer=ann; saw=all; verdict=approve"),
                                   found("family=human; reviewer=bo; saw=all; verdict=approve")), [])

    def test_partial_review(self):
        gaps = self.gaps(found("model=gemini-3; saw=src/auth.py; verdict=approve"),
                         found("model=gpt-6; saw=src/auth.py; verdict=approve"))
        self.assertEqual(gaps, ["src/cart.py is normal risk and wants 1 reviewer; seen by nobody."])

    def test_asked_for_changes(self):
        ask = found("model=gpt-6; saw=all; verdict=changes", "commit 1")
        self.assertIn("openai asked for changes (commit 1) and has not approved since.",
                      self.gaps(found("model=claude-opus-5; saw=all; verdict=approve"), ask))
        later = found("model=gpt-6; saw=all; verdict=approve", "commit 2")
        self.assertEqual(self.gaps(found("model=claude-opus-5; saw=all; verdict=approve"), ask, later), [])

    def test_older_review(self):
        gaps = self.gaps(found("model=claude-opus-5; saw=all; verdict=approve; commit=bbbbbbb"),
                         found("model=gpt-6; saw=all; verdict=approve; commit=aaaaaaa"), history=Fake())
        self.assertEqual(gaps, ["src/auth.py is high risk and wants 2 independent reviewers; seen by 1: anthropic.",
                                "src/auth.py changed after the review by openai."])

    def test_older_review_of_a_file_that_needs_none(self):
        class DocsChanged(Fake):
            def changed_after(self, commit):
                return {"docs/how.md"} if commit == "aaaaaaa1" else set()

        changes = [Change("src/auth.py"), Change("docs/how.md")]
        notes = [found("model=claude-opus-5; saw=all; verdict=approve; commit=aaaaaaa"),
                 found("model=gpt-6; saw=all; verdict=approve; commit=aaaaaaa")]
        d = score(changes, notes, history=DocsChanged()).to_dict()
        self.assertEqual(d["gaps"], [])
        self.assertEqual(d["files"][0]["older_review_by"], ["anthropic", "openai"])

    def test_commit_from_elsewhere_not_counted(self):
        d = score(self.changes, [found("model=gpt-6; saw=all; verdict=approve; commit=ccccccc"),
                                 found("model=gemini-3; saw=all; verdict=approve; commit=aaaaaaa")],
                  history=Fake()).to_dict()
        self.assertEqual(d["independence"], 1)
        self.assertIn("not part of this change", d["notes"][0]["why_not"])
        d = score(self.changes, [found("model=gpt-6; saw=all; verdict=approve; commit=abcdef0")], history=Fake()).to_dict()
        self.assertIn("too short", d["notes"][0]["why_not"])

    def test_newest_note_decides(self):
        # A comment about the older commit is read last, but the approve in the newer commit is newer.
        ask = found("model=gpt-6; saw=all; verdict=changes; commit=aaaaaaa", "comment by owner")
        later = found("model=gpt-6; saw=all; verdict=approve; commit=bbbbbbb", "commit bbbbbbb")
        self.assertEqual(self.gaps(later, ask, found("model=claude-opus-5; saw=all; verdict=approve"), history=Fake()), [])
        newer_ask = found("model=gpt-6; saw=all; verdict=changes; commit=bbbbbbb", "comment by owner")
        older_ok = found("model=gpt-6; saw=all; verdict=approve; commit=aaaaaaa", "commit aaaaaaa")
        self.assertIn("openai asked for changes (comment by owner) and has not approved since.",
                      self.gaps(newer_ask, older_ok, history=Fake()))

    def test_docs_only_change_needs_nothing(self):
        self.assertEqual(score([Change("docs/a.md"), Change("README.md")], []).to_dict()["gaps"], [])

    def test_default_risk(self):
        level = {c["path"]: c["level"] for c in score([Change(p) for p in [
            "src/auth/handlers.py", "src/authService.ts", "lib/sign_in.py", "tokenizer.py", "author.py", "AUTHORS.md",
            "docs/auth.md", "requirements.txt", "requirements-dev.txt", ".github/workflows/ci.yml", "uv.lock",
            "payments/api.py", "src/cart.py", "db/migrations/001.sql", "oauth2/cb.py", "JWTToken.ts",
            "OAuth2Client.java", "docs/requirements.txt"]], []).files}
        self.assertEqual({p for p, l in level.items() if l == "high"},
                         {"src/auth/handlers.py", "src/authService.ts", "lib/sign_in.py", "requirements.txt",
                          "requirements-dev.txt", ".github/workflows/ci.yml", "uv.lock", "payments/api.py",
                          "db/migrations/001.sql", "oauth2/cb.py", "JWTToken.ts", "OAuth2Client.java",
                          "docs/requirements.txt"})
        self.assertEqual({p for p, l in level.items() if l == "low"}, {"AUTHORS.md", "docs/auth.md"})

    def test_spelling(self):
        d = score(self.changes, [found("family=human; reviewer=Ann; saw=all; verdict=approve"),
                                 found("family=human; reviewer=ann; saw=all; verdict=approve"),
                                 found("family=open-ai; saw=all; verdict=approve")]).to_dict()
        self.assertEqual(d["reviewers"], ["ann (person)", "open-ai"])
        self.assertIn("family open-ai is not one we know", d["problems"][0])

    def test_comments(self):
        problems = []
        body = "Looks fine.\nReview-Note: model=gpt-6; saw=all; verdict=approve; commit=abcdef0"
        comments = [
            {"body": body, "user": {"login": "owner"}, "author_association": "OWNER"},
            {"body": body, "user": {"login": "review-bot[bot]", "type": "Bot"}, "author_association": "NONE"},
            {"body": body, "user": {"login": "stranger"}, "author_association": "NONE"},
            {"body": "Review-Note: model=gpt-6; saw=all; verdict=approve", "user": {"login": "owner"},
             "author_association": "OWNER"},
            {"body": 3}, "junk",
        ]
        got = reviews.notes_from_comments(comments, problems)
        self.assertEqual([f.counted for f in got], [True, False, False, False])
        self.assertIn("--bots", got[1].why_not)
        self.assertIn("maintainer", got[2].why_not)
        got = reviews.notes_from_comments(comments, [], ["Review-Bot[bot]", "stranger"])
        self.assertEqual([f.counted for f in got], [True, True, False, False])
        self.assertIn("commit=", got[3].why_not)
        self.assertEqual(len(problems), 2)
        self.assertEqual(reviews.notes_from_comments({"a": 1}, problems), [])
        report = {"body": reviews.MARKER + "\nReview-Note: model=gpt-6; saw=all; verdict=approve; commit=abcdef0",
                  "user": {"login": "github-actions[bot]", "type": "Bot"}}
        self.assertEqual(reviews.notes_from_comments([report], problems), [])
        self.assertEqual(len(reviews.notes_from_comments([[comments[0]], [comments[1]]], problems)), 2)

    def test_rules(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "r.toml")
            path.write_text('[[risk]]\nlevel = "high"\nfamilies = 3\npaths = ["src/cart.py"]\n'
                            '[otherwise]\nlevel = "normal"\nfamilies = 0\n')
            rules = reviews.load_rules(path)
            gaps = score(self.changes, [found("model=gpt-6; saw=all; verdict=approve")], rules).to_dict()["gaps"]
            self.assertEqual(gaps, ["src/cart.py is high risk and wants 3 independent reviewers; seen by 1: openai."])
            for text, wanted in {"[[risk]]\nfamilies = 1\n": "paths", "[[risk]]\npaths = ['a']\nfamilies = true\n":
                                 "whole number", "x = 1": "unknown parts", "[[risk]]\npaths = ['a']\nwho = 1": "nothing else",
                                 "risk = 1": "\\[\\[risk\\]\\]", "[[": "r.toml"}.items():
                path.write_text(text)
                with self.subTest(text), self.assertRaisesRegex(NoteError, wanted):
                    reviews.load_rules(path)

    def test_outputs(self):
        d = score([Change("src/<b>@x|y.py")], [found("family=human; reviewer=@ann; saw=all; verdict=approve"),
                                              found("model=gpt-6; saw=nothing; verdict=approve")]).to_dict()
        md = reviews.as_markdown(d)
        self.assertNotIn("<b>", md)
        self.assertNotIn("@ann", md)
        self.assertTrue(md.startswith("<!-- claim-check reviews -->"))
        self.assertTrue(reviews.as_text(d).isascii())
        self.assertEqual(json.loads(reviews.as_badge(d))["message"], "2 reviewers, 100% seen")
        self.assertEqual(json.loads(reviews.as_badge(score([], []).to_dict()))["message"], "no notes")
        hidden = [Found(parse_note("model=gpt-6; saw=all; verdict=approve"), "x", False, "no")]
        self.assertEqual(json.loads(reviews.as_badge(score([], hidden).to_dict()))["message"], "no counted notes")

    def test_no_links_or_pictures(self):
        md = reviews.as_markdown(score([Change("a\rb.py")], [Found(parse_note(
            "family=human; reviewer=![x](https://e.example/p.png); saw=all; verdict=approve"), "[ok](https://e.example)",
            False, "x")]).to_dict())
        self.assertNotIn("![x](", md)
        self.assertNotIn("[ok](", md)
        md = reviews.as_markdown(score([Change("a.py")], [found("family=human; reviewer=x; model=https://e.example; "
                                                                "saw=all; verdict=approve; see=www.e.example")]).to_dict())
        self.assertNotIn("https://e.example", md)
        self.assertNotIn("www.e", md)
        self.assertNotIn("\r", md)


def call(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


class FromGit(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        self.env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "t",
                    "GIT_COMMITTER_EMAIL": "t@x", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        self.git("init", "-q", "-b", "main")
        self.commit({"README.md": "hi"}, "start")
        self.git("branch", "base")

    def tearDown(self):
        self.dir.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True, capture_output=True,
                              text=True).stdout.strip()

    def commit(self, files, message):
        for name, text in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run_reviews(self, *more):
        old = os.getcwd()
        os.chdir(self.root)
        try:
            return call("reviews", "--base", "base", "--format", "json", *more)
        finally:
            os.chdir(old)

    def test_a_change_with_notes(self):
        self.commit({"src/auth.py": "a\n", "docs/x.md": "d\n"},
                    "Add sign-in\n\nReview-Note: model=claude-opus-5; saw=all; verdict=approve")
        self.commit({"src/auth.py": "a\nb\n"}, "Fix\n\nReview-Note: model=gpt-6; saw=src/auth.py; verdict=approve\n"
                                                "Review-Note: nonsense")
        code, out, _ = self.run_reviews()
        d = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(d["reviewers"], ["anthropic", "openai"])
        self.assertEqual([f["path"] for f in d["files"]], ["docs/x.md", "src/auth.py"])
        self.assertEqual(d["gaps"], ["src/auth.py is high risk and wants 2 independent reviewers; seen by 1: openai.",
                                     "src/auth.py changed after the review by anthropic."])
        self.assertEqual(len(d["notes"][0]["commit"]), len(self.git("rev-parse", "HEAD")))
        self.assertEqual(len(d["problems"]), 1)
        self.assertEqual(self.run_reviews("--strict")[0], 1)

    def test_notes_file_and_comments(self):
        head = self.commit({"a.py": "x\n"}, "Add a")
        notes = self.root / "notes.txt"
        notes.write_text("Review-Note: model=gemini-3; saw=all; verdict=approve\n")
        comments = self.root / "c.json"
        comments.write_text(json.dumps([{"body": f"Review-Note: model=gpt-6; saw=all; verdict=approve; commit={head[:12]}",
                                         "user": {"login": "o"}, "author_association": "OWNER"}]))
        d = json.loads(self.run_reviews("--notes", notes, "--comments", comments)[1])
        self.assertEqual((d["reviewers"], d["gaps"]), (["google", "openai"], []))
        comments.write_text("{")
        self.assertEqual(self.run_reviews("--comments", comments)[0], 2)

    def test_settings_do_not_hide_a_changed_file(self):
        self.git("config", "diff.relative", "true")
        self.commit({"src/a.py": "x\n", "docs/a.md": "x\n"}, "Add a")
        done = reviews.from_git("base", cwd=self.root / "docs")[0]
        self.assertEqual([c.path for c in done], ["docs/a.md", "src/a.py"])

    def test_a_change_can_not_hide_its_own_submodule(self):
        one, two = self.git("rev-parse", "HEAD"), self.commit({"a.txt": "x"}, "second")
        entry = '[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n'
        (self.root / ".gitmodules").write_text(entry)
        self.git("add", ".gitmodules")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{one},lib")
        self.git("commit", "-q", "-m", "submodule")
        self.git("branch", "-f", "base")
        (self.root / ".gitmodules").write_text(entry + "\tignore = all\n")
        self.git("add", ".gitmodules")
        self.git("update-index", "--cacheinfo", f"160000,{two},lib")
        self.git("commit", "-q", "-m", "newer submodule")
        self.assertEqual([c.path for c in reviews.from_git("base", cwd=self.root)[0]], [".gitmodules", "lib"])

    def test_no_trailers(self):
        self.commit({"a.py": "x\n"}, "Add a\n\nReview-Note: model=gpt-6; saw=all; verdict=approve")
        d = json.loads(self.run_reviews("--no-trailers")[1])
        self.assertEqual(d["independence"], 0)
        self.assertIn("not counted", d["notes"][0]["why_not"])

    def test_each_change(self):
        self.commit({"src/login.py": "x\n"}, "Add login (#1)\n\nReview-Note: model=claude-opus-5; saw=all; verdict=approve\n"
                                              "Review-Note: model=gpt-6; saw=all; verdict=approve")
        self.commit({"src/cart.py": "x\n"}, "Add cart (#2)")
        code, out, _ = self.run_reviews("--each")
        d = json.loads(out)
        self.assertEqual([r["subject"] for r in d["changes"]], ["Add cart (#2)", "Add login (#1)"])
        self.assertEqual((d["with_notes"], d["two_or_more"], d["without_gaps"]), (1, 1, 1))
        self.assertEqual(json.loads(self.run_reviews("--each", "--format=badge")[1])["message"], "1 of 2 changes by 2+")
        self.assertEqual(len(json.loads(self.run_reviews("--each", "--last", "1")[1])["changes"]), 1)
        self.assertEqual(self.run_reviews("--each", "--strict")[0], 1)
        self.assertEqual(self.run_reviews("--each", "--no-trailers")[0], 2)

    def test_bad_refs(self):
        self.assertEqual(self.run_reviews("--head=--output=x")[0], 2)
        self.assertEqual(self.run_reviews("--head", "no-such-branch")[0], 2)
        code, _, err = self.run_reviews("--base", "no-such-branch")
        self.assertEqual((code, len(err.splitlines())), (2, 1))
        self.assertIn("--base", err)

    def test_outside_a_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {**self.env, "GIT_CEILING_DIRECTORIES": str(Path(folder).parent), "PYTHONPATH": str(ROOT)}
            for more in ([], ["--each"]):
                p = subprocess.run([sys.executable, "-m", "claim_check", "reviews", *more], cwd=folder, env=env,
                                   capture_output=True, text=True)
                with self.subTest(more):
                    self.assertEqual((p.returncode, len(p.stderr.splitlines())), (2, 1))
                    self.assertIn("not a git repository", p.stderr)

    def test_names_that_the_terminal_cant_show(self):
        self.commit({"\u00e9\u65e5.py": "x\n"}, "Add \u65e5\n\nReview-Note: family=human; reviewer=ann; run=\u65e5; "
                                               "saw=all; verdict=approve")
        env = {**self.env, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0", "PYTHONPATH": str(ROOT)}
        for more in (["--format=text"], ["--format=markdown"], ["--each"], ["--each", "--format=markdown"]):
            p = subprocess.run([sys.executable, "-m", "claim_check", "reviews", "--base", "base", *more],
                               cwd=self.root, env=env, capture_output=True)
            with self.subTest(more):
                self.assertEqual((p.returncode, p.stderr), (0, b""))
                self.assertIn("\\u65e5", p.stdout.decode("cp1252"))


if __name__ == "__main__":
    unittest.main()
