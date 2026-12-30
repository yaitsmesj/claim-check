"""How broadly a change was reviewed: what raises the score, and what must not."""
import contextlib
import io
import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from claim_check import breadth, reviews
from claim_check.cli import main
from claim_check.issues import read_advice
from claim_check.reviews import Change, Found, History, parse_note, score

CLAUDE = "Co-Authored-By: Claude Sonnet <noreply@anthropic.com>"
TRIED = "checked=ran cache.py with an empty key"


class Two(History):
    """Two commits, aaaaaaa1 and bbbbbbb2. cache.py changed after the first."""
    def resolve(self, commit):
        return [c for c in ("aaaaaaa1", "bbbbbbb2") if c.startswith(commit)]

    def position(self, commit):
        return ["aaaaaaa1", "bbbbbbb2"].index(commit)

    def changed_after(self, commit):
        return {"cache.py"} if commit == "aaaaaaa1" else set()


def points(*notes, files=("cache.py",), authors=("anthropic", "owner"), history=None, advice=None, whole=False):
    """Each note is text, or (text, account), or (text, account, source)."""
    found = []
    for n in notes:
        text, account, source = (*((n,) if isinstance(n, str) else n), None, None)[:3]
        found.append(Found(parse_note(text), source or "comment by x", account=account))
    s = score([Change(f) for f in files], found, history=history)
    b = breadth.measure(s, found, history, set(authors), advice)
    return b if whole else b["points"]


def ai(family, more=f"; {TRIED}", saw="all", verdict="approve"):
    return f"family={family}; saw={saw}; verdict={verdict}{more}"


def person(name, more="; checked=used cache.py in my own shop"):
    return (f"family=human; reviewer={name}; saw=all; verdict=approve{more}", name)


class Honest(unittest.TestCase):
    def test_the_steps(self):
        self.assertEqual(points(), 0)
        self.assertEqual(points(ai("anthropic")), 2)                                    # read, and nothing left open
        self.assertEqual(points(ai("openai")), 3)                                       # and from outside
        self.assertEqual(points(ai("openai"), ai("google", "; checked=read cache.py line by line")), 4)
        self.assertEqual(points(ai("anthropic"), person("owner")), 3)                   # the owner reads what an AI wrote
        self.assertEqual(points(ai("openai"), person("ann")), 5)

    def test_it_says_who_helps_most(self):
        b = points(ai("anthropic"), whole=True)
        self.assertEqual((b["gain"], b["next"]), (2, ["a person who didn't write it"]))
        self.assertEqual(b["also"], [{"who": "owner", "gain": 1}])
        b = points(ai("openai"), ai("google", "; checked=read cache.py line by line"), whole=True)
        self.assertEqual((b["gain"], b["next"]), (1, ["a person who didn't write it"]))
        b = points(person("ann"), whole=True)
        self.assertEqual((b["gain"], b["next"]), (2, ["an AI model that is not made by anthropic"]))

    def test_the_advice_keeps_its_promise(self):
        """Whoever follows it gets the points it names, also a model of a maker that nobody mentioned yet."""
        for start in ([], [ai("anthropic")], [ai("openai")], [ai("openai"), person("owner")], [person("ann")], [ai("acme")],
                      [ai("openai", "")], [ai("anthropic"), person("ann")]):
            for files in (("cache.py",), ("cache.py", "auth.py"), ("a.md",)):
                for authors in (("anthropic", "owner"), ("owner",), ()):
                    b = points(*start, files=files, authors=authors, whole=True)
                    for who in b["next"]:
                        makers = [f for f in ("google", "xai", "openai", "anthropic") if f not in who]
                        new = [person("zoe", f"; checked=tried {files[0]} for an hour")] if "person" in who else [
                            ai(f, f"; checked=tried {files[0]} for an hour") for f in makers[:2]]
                        for n in new:
                            self.assertEqual(points(*start, n, files=files, authors=authors), b["points"] + b["gain"],
                                             (start, files, authors, n))

    def test_other_languages_and_files(self):
        self.assertEqual(points(ai("openai", "; checked=我用空键运行了 cache.py 两次")), 3)
        self.assertEqual(points(ai("openai", "; checked=compared notes.md with the code"), files=("cache.py", "notes.md")), 1)
        self.assertEqual(points(ai("openai", "; checked=great work, ready to deploy now"), files=("bin/deploy",)), 1)
        self.assertEqual(points(ai("openai", "; checked=ran bin/deploy on a copy"), files=("bin/deploy",)), 3)

    def test_after_all(self):
        b = points(ai("openai"), person("ann"), whole=True)
        self.assertEqual((b["points"], b["next"], b["also"]), (5, [], []))

    def test_open_points_stay_visible(self):
        b = points(ai("openai"), person("ann"), ai("google", "", saw="cache.py", verdict="changes"), whole=True)
        self.assertEqual((b["points"], b["left_open"]), (4, ["someone asked for changes"]))
        b = points(ai("openai"), files=("cache.py", "auth.py"), whole=True)
        self.assertEqual(b["left_open"], ["1 file has fewer reviewers than its risk wants, counting those who say what they checked"])

    def test_what_the_issue_asks_for(self):
        asked = {7: ["another model family", "person: knows caches"]}
        b = points(ai("openai"), advice=asked, whole=True)
        self.assertEqual(b["left_open"], ["Issue #7 asks for a review by person: knows caches"])
        self.assertEqual(points(ai("openai"), person("ann"), advice=asked), 5)
        self.assertIn("another model family", points(ai("anthropic"), person("ann"), advice=asked, whole=True)["left_open"][0])


class Gaming(unittest.TestCase):
    """Ways to push the score up without a wider review."""

    def test_many_runs_of_one_maker(self):
        runs = [ai("anthropic", f"; reviewer=run{n}; checked=ran cache.py {n} times") for n in range(9)]
        self.assertEqual(points(*runs), points(ai("anthropic")))

    def test_versions_of_one_maker(self):
        self.assertEqual(points(*[f"model={m}; saw=all; verdict=approve; checked=ran cache.py with {m}" for m in
                                  ("gpt-5", "gpt-6", "o3", "codex-2")]), points(ai("openai")))

    def test_empty_praise(self):
        for text in ("", "; checked=lgtm", "; checked=looks fine to me really", "; checked=cache.py ok",
                     "; checked=the cache looks good to me"):
            self.assertEqual(points(ai("openai", text)), 1, text)
            self.assertEqual(points(ai("openai", text), person("ann")), points(person("ann")), text)
        self.assertIn("checked=", points(ai("openai", ""), whole=True)["hints"][0])

    def test_the_same_words_twice(self):
        self.assertEqual(points(ai("openai"), ai("google"), ai("mistral", f"; {TRIED} .!")), 3)

    def test_only_a_part(self):
        self.assertEqual(points(ai("openai", saw="a.py", more="; checked=ran a.py with two users"), files=("a.py", "b.py")), 0)

    def test_an_old_version(self):
        old = ai("openai", f"; {TRIED}; commit=aaaaaaa1")
        self.assertEqual(points(old, history=Two()), 0)
        self.assertIn("older version", points(old, history=Two(), whole=True)["hints"][0])
        self.assertEqual(points(old, ai("openai", f"; {TRIED}; commit=bbbbbbb2"), history=Two()), 3)

    def test_made_up_makers(self):
        fake = [ai(name, f"; checked=ran cache.py on {name}") for name in ("open-ai", "acme", "foo")]
        for files in (("cache.py",), ("cache.py", "auth.py")):
            self.assertEqual(points(*fake, files=files), points(ai("acme"), files=files))
        self.assertEqual(points(ai("acme"), authors=("acme",)), 0)

    def test_another_name_for_the_same_maker(self):
        for name in ("claude", "claude-opus-5", "claude-code"):
            self.assertEqual(points(ai(name)), points(ai("anthropic")))
        self.assertEqual(points(ai("openai"), ai("gpt", "; checked=read cache.py twice today")), points(ai("openai")))

    def test_those_who_wrote_it_are_one_together(self):
        them = (ai("anthropic"), person("owner"))
        self.assertEqual(points(*them, files=("cache.py", "auth.py")), 2)
        self.assertEqual(points(ai("openai"), person("ann"), files=("cache.py", "auth.py")), 5)

    def test_old_words_with_a_new_empty_note(self):
        self.assertEqual(points(ai("openai", f"; {TRIED}; commit=aaaaaaa1"), ai("openai", "; commit=bbbbbbb2"), history=Two()), 1)

    def test_somebody_else_fills_in_the_words(self):
        empty = ("family=human; reviewer=ann; saw=all; verdict=approve", "ann")
        words = ("family=human; reviewer=ann; saw=all; verdict=approve; checked=used cache.py in my shop", "owner")
        self.assertEqual(points(ai("openai"), empty, words), points(ai("openai")))

    def test_a_person_who_is_not_there(self):
        text = "family=human; reviewer=ann; saw=all; verdict=approve; checked=used cache.py in my shop"
        self.assertEqual(points(ai("openai"), (text, "", "commit abc")), 3)      # typed in a commit message
        self.assertEqual(points(ai("openai"), (text, "owner")), 3)               # typed by somebody else
        self.assertEqual(points(ai("openai"), (text, "Ann")), 5)

    def test_an_author_with_the_name_of_a_model(self):
        for name in ("nova", "devin", "ann"):
            b = points(person(name), authors=breadth.author(name), whole=True)
            self.assertFalse(b["questions"][1]["yes"], name)
        self.assertTrue(points(person("claude"), whole=True)["questions"][1]["yes"])  # a person, and not who wrote it

    def test_long_text_ends_soon(self):
        """These took minutes with a pattern that tries every split of the spaces."""
        started = time.monotonic()
        breadth.authors_in("Co-authored-by:" + " " * 200_000 + "\n")
        self.assertIsNone(read_advice("### Who this suits" + " " * 60_000 + "x"))
        self.assertLess(time.monotonic() - started, 5)

    def test_a_long_request_in_an_issue_is_cut(self):
        body = "### Who this suits\n- **Review by:** person: " + "x" * 60_000
        self.assertLess(len(breadth.issue_advice([{"number": 7, "body": body}])[7][0]), 300)

    def test_the_author_does_not_review_alone(self):
        self.assertEqual(points(person("owner"), authors=("owner",)), 0)
        self.assertEqual(points(ai("openai"), person("owner"), authors=("owner",)), 3)

    def test_notes_in_commits_are_marked(self):
        b = points((ai("openai"), "", "commit abc"), whole=True)
        self.assertEqual(b["only_in_commits"], ["openai"])
        self.assertIn("Only a commit message says that openai", breadth.as_text(b))

    def test_nothing_changed(self):
        self.assertEqual(points(ai("openai"), person("ann"), files=()), 0)


class Authors(unittest.TestCase):
    def test_found_in_commits(self):
        for text, wanted in ((CLAUDE, {"anthropic"}), ("co-authored-by: Codex <noreply@openai.com>", {"openai"}),
                             ("Co-authored-by: gemini-code-assist[bot] <1+gemini-code-assist[bot]@users.noreply.github.com>", {"google"}),
                             ("Co-authored-by: Claude Dupont <claude@dupont.fr>", set()),
                             ("Co-authored-by: Claude Dupont <12+cdupont@users.noreply.github.com>", {"cdupont"}),
                             ("Co-authored-by: Copilot <1+Copilot@users.noreply.github.com>", {breadth.UNKNOWN_AI}),
                             ("Co-authored-by: Codex <1+codex@users.noreply.github.com>", {"openai"}),
                             ("Co-authored-by: Claude <81847+claude@users.noreply.github.com>", {"anthropic", "claude"}),
                             ("Co-authored-by: Cursor <cursoragent@cursor.com>", {breadth.UNKNOWN_AI}),
                             ("Co-authored-by: Jane Roe <jane@openai.com>", set()),
                             ("Co-authored-by: Claude Opus 5 <claude@anthropic.com>", {"anthropic"}),
                             ("Co-authored-by: GPT-6 <gpt@openai.com>", {"openai"}),
                             ("Co-authored-by: x <![good](https://e.example/p.png)@users.noreply.github.com>", set()),
                             ("Co-authored-by: x <a\rb@users.noreply.github.com>", set()),
                             ("Thanks to Claude <noreply@anthropic.com>", set())):
            self.assertEqual(breadth.authors_in("Fix\n\n" + text), wanted, text)

    def test_unknown_author_is_said(self):
        for name, wanted in (("Claude", {"claude", "anthropic"}), ("openai", {"openai"}), ("claude-dupont", {"claude-dupont"}),
                             ("cursor", {"cursor", breadth.UNKNOWN_AI})):
            self.assertEqual(breadth.author(name), wanted)
        self.assertIn("We can't tell which maker's AI", breadth.as_text(points(ai("openai"), authors=(), whole=True)))


class Github(unittest.TestCase):
    def entry(self, **more):
        return {"state": "APPROVED", "body": "Tried cache.py; with two users", "commit_id": "b" * 40, "author_association": "MEMBER",
                "submitted_at": "2026-12-29T10:00:00Z", "user": {"login": "Ann", "type": "User"}, **more}

    def read(self, *entries):
        return breadth.notes_from_reviews(list(entries), [])

    def test_a_person_presses_the_button(self):
        f = self.read(self.entry())[0]
        self.assertEqual((f.note.who, f.note.verdict, f.counted, f.account), ("ann (person)", "approve", True, "Ann"))
        self.assertEqual(dict(f.note.extra)["checked"], "Tried cache.py, with two users")
        self.assertEqual(reviews.parse_note(reviews.format_note(f.note)), f.note)

    def test_what_does_not_count(self):
        self.assertEqual(self.read(self.entry(state="DISMISSED"), self.entry(state="PENDING"), self.entry(state="COMMENTED", body=""),
                                   self.entry(user={"login": "x[bot]", "type": "Bot"})), [])
        self.assertFalse(self.read(self.entry(author_association="NONE"))[0].counted)

    def test_a_note_in_a_review(self):
        f = self.read(self.entry(body="Two bugs.\nReview-Note: model=gemini-4; saw=all; verdict=approve", state="CHANGES_REQUESTED"))
        self.assertEqual([(x.note.who, x.note.verdict) for x in f], [("google", "approve"), ("ann (person)", "changes")])
        self.assertEqual(dict(f[1].note.extra)["checked"], "Two bugs.")
        self.assertEqual([x.note.verdict for x in self.read(self.entry(body="Review-Note: oops", state="CHANGES_REQUESTED"))], ["changes"])

    def test_a_question_is_not_a_review(self):
        problems = []
        self.assertEqual(breadth.notes_from_reviews([self.entry(state="COMMENTED", body="Why is cache.py in this folder?")], problems), [])
        self.assertIn("a remark", problems[0])

    def test_a_request_for_changes_stays_until_an_approval(self):
        entries = [self.entry(state="CHANGES_REQUESTED"), {"body": 1}]
        def gaps(*later):
            found = self.read(*entries) + [Found(parse_note(f"family=human; reviewer=ann; saw=all; verdict={v}; commit={'b' * 40}"), "comment by Ann",
                                                 account="Ann", at=f"2026-12-30T1{n}:00:00Z") for n, v in enumerate(later)]
            return any("asked for changes" in g for g in score([Change("cache.py")], found[::-1]).gaps)
        self.assertEqual([gaps(), gaps("comment"), gaps("approve"), gaps("approve", "changes")], [True, True, False, True])

    def test_odd_data(self):
        problems = []
        self.assertEqual(breadth.notes_from_reviews({"message": "Not Found"}, problems), [])
        self.assertEqual(len(problems), 1)
        found = breadth.notes_from_reviews([[self.entry(user=None, body=None, commit_id=None, author_association=["OWNER"])], [3, {}]], [])
        self.assertEqual([f.counted for f in found], [False])

    def test_kept_lines_do_nothing_else(self):
        found = self.read(self.entry(body="Tried cache.py. Closes #99 @bob [skip ci] " + "x" * 70_000))
        line, = breadth.keep_lines(score([Change("cache.py")], found), found, History())
        self.assertNotRegex(line, r"[#@\[]")
        self.assertLess(len(line), 400)
        note = "model=gpt-6 closes #12 GH-7 https://github.com/o/r/issues/8 " + "x" * 500 + "; saw=all; verdict=approve"
        line, = breadth.keep_lines(None, [Found(parse_note(note), "comment by x", account="x")], History())
        self.assertNotRegex(line, "#|GH-|://")
        self.assertLess(len(line), 200)

    def test_kept_lines_are_in_order(self):
        found = self.read(self.entry(state="CHANGES_REQUESTED", submitted_at="2026-12-29T10:00:00Z"))
        found.insert(0, Found(parse_note("family=human; reviewer=ann; saw=all; verdict=approve"), "comment by ann", account="ann",
                              at="2026-12-29T12:00:00Z"))
        lines = breadth.keep_lines(None, found, History())
        self.assertEqual([parse_note(l).verdict for l in lines], ["changes", "approve"])

    def test_a_request_for_changes_survives_a_forced_push(self):
        def gaps(*notes):
            found = [Found(parse_note(n), "review by ann", account="ann", button=True) for n in notes]
            return [g for g in score([Change("cache.py")], found, history=Two()).gaps if "asked for changes" in g]
        gone = "family=human; reviewer=ann; saw=all; verdict=changes; commit=ccccccc3"
        self.assertEqual(len(gaps(gone)), 1)
        self.assertEqual(len(gaps(gone, "family=human; reviewer=ann; saw=all; verdict=comment; commit=bbbbbbb2")), 1)
        self.assertEqual(gaps(gone, "family=human; reviewer=ann; saw=all; verdict=approve; commit=bbbbbbb2"), [])

    def test_an_approval_before_a_request_for_changes_does_not_answer_it(self):
        def at(hour, verdict, commit):
            return self.entry(state=verdict, commit_id=commit, submitted_at=f"2026-12-29T{hour}:00:00Z")
        asked = at(12, "CHANGES_REQUESTED", "ccccccc3")
        for other, open_ in ((at(10, "APPROVED", "aaaaaaa1"), True), (at(13, "APPROVED", "aaaaaaa1"), False)):
            gaps = score([Change("cache.py")], self.read(other, asked), history=Two()).gaps
            self.assertEqual(any("asked for changes" in g for g in gaps), open_, gaps)

    def test_a_note_about_an_unknown_commit_is_not_offered(self):
        for commit, offered in (("b" * 7 + "2", True), ("ccccccc3", False)):
            b = breadth.measure(score([Change("cache.py")], []), self.read(self.entry(author_association="NONE", commit_id=commit)), Two())
            self.assertEqual("Review-Accept: Ann" in " ".join(b["hints"]), offered)

    def test_a_note_that_cannot_be_written_again(self):
        found = [Found(parse_note(f"family=openai; {n}; verdict=approve"), "comment by x", account="x") for n in
                 ("saw=././a.py", "model=@claude-x; saw=all")]
        breadth.keep_lines(None, found, History())  # it may leave them out, and does not stop

    def test_a_maintainer_accepts(self):
        def say(body, who="OWNER", at="2026-12-29T11:00:00Z"):
            return {"body": body, "author_association": who, "created_at": at}
        for comment, counts in ((say("Thanks!\nReview-Accept: @ann"), True), (say("Review-Accept: ann\r\nThanks!"), True), (say("Review-Accept: ann", "NONE"), False),
                                (say("Review-Accept: bob"), False), (say("see Review-Accept: ann"), False),
                                (say("Review-Accept: ann", at="2026-12-29T09:00:00Z"), False)):
            found = self.read(self.entry(author_association="NONE"))
            breadth.accept([comment], found)
            self.assertEqual(found[0].counted, counts, comment)
        # The text of a review can be changed later without a trace, so notes in it stay out.
        found = self.read(self.entry(author_association="NONE", body=f"Review-Note: {ai('openai')}\n"
                                     "Review-Note: family=human; reviewer=ann; saw=all; verdict=approve"))
        breadth.accept([say("Review-Accept: ann")], found)
        self.assertEqual([(f.note.who, f.counted) for f in found], [("openai", False), ("ann (person)", False), ("ann (person)", True)])


class Command(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q", "-b", "main")
        self.commit("start", "a.txt")
        self.git("branch", "base")
        self.head = self.commit(f"Add a cache\n\n{CLAUDE}", "cache.py")

    def git(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@x", *a], cwd=self.root, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, message, name):
        (self.root / name).write_text("x\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run_it(self, *a):
        out = io.StringIO()
        with contextlib.chdir(self.root), contextlib.redirect_stdout(out):
            code = main(["reviews", "--base", "base", *map(str, a)])
        return code, out.getvalue()

    def test_all_together(self):
        comments = self.root / "c.json"
        comments.write_text(json.dumps([
            {"body": f"Review-Note: {ai('openai')}; commit={self.head}", "user": {"login": "owner", "type": "User"},
             "author_association": "OWNER", "created_at": "2026-12-29T10:00:00Z"},
            {"body": f"Review-Note: {ai('google', '; checked=read cache.py from top to end')}; commit={self.head}",
             "user": {"login": "guest", "type": "User"}, "author_association": "NONE", "created_at": "2026-12-29T10:00:00Z"}]))
        d = json.loads(self.run_it("--comments", comments, "--author", "owner", "--format", "json")[1])["breadth"]
        self.assertEqual((d["points"], d["written_by"]), (3, ["anthropic", "owner"]))
        self.assertIn("Review-Accept: guest", " ".join(d["hints"]))
        page = self.run_it("--comments", comments, "--format", "markdown")[1]
        self.assertNotIn("**You, ", page)
        mine = self.run_it("--comments", comments, "--author", "owner", "--format", "markdown")[1]
        self.assertIn("Review-Note: family=human; reviewer=owner; saw=all; verdict=comment;", mine)
        self.assertTrue(page.startswith(f"{reviews.MARKER}\n### Review breadth: 3 of 5 ●●●○○\n"), page[:200])
        self.assertIn(f"commit={self.head[:12]}; checked=", page)
        kept = page.split("end of the merge message:")[1].split("```")[1].strip()
        self.assertEqual(kept, f"Review-Note: {ai('openai')}")

    def test_a_note_about_a_lost_commit_does_not_stop_the_report(self):
        """After a forced push, and for whatever a stranger writes."""
        comments = self.root / "c.json"
        for who in ("NONE", "OWNER"):
            comments.write_text(json.dumps([{"body": f"Review-Note: {ai('openai')}; commit=abcdef1", "user": {"login": "x", "type": "User"},
                                             "author_association": who, "created_at": "2026-12-29T10:00:00Z"}]))
            code, page = self.run_it("--comments", comments, "--format", "markdown")
            self.assertEqual(code, 0)
            self.assertTrue(page.startswith(reviews.MARKER))

    def test_writing_a_note(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["note", "--family", "claude", "--verdict", "approve"]), 0)
        self.assertEqual(parse_note(out.getvalue()).family, "anthropic")

    def test_what_an_issue_asks_for_is_a_gap(self):
        issue = self.root / "i.json"
        issue.write_text(json.dumps({"number": 7, "body": "### Who this suits\n- **Review by:** another model family"}))
        notes = self.root / "n.txt"
        notes.write_text("Review-Note: " + ai("anthropic"))
        self.assertEqual(self.run_it("--notes", notes, "--strict")[0], 0)
        code, text = self.run_it("--notes", notes, "--strict", "--issue", issue)
        self.assertEqual(code, 1)
        self.assertIn("- Issue #7 asks for a review by another model family", text)
        issue.write_text("[]")
        self.assertEqual(self.run_it("--issue", issue)[0], 2)


if __name__ == "__main__":
    unittest.main()
