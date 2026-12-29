"""The list "Who this suits" in an issue: reading it, and choosing with it."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from claim_check import issues
from claim_check.cli import main

ROOT = Path(__file__).resolve().parents[1]
BODY = """Some text.

- **Suits:** not this one

### Who this suits

- **Suits:** mid model
- **Needs:** run code; web
- **Size:** small
- **Start with:** `a.py`; `b/` (the second part)
- **Run:** `claim-check gate`
- **Watch out:** One thing: be careful; really.
- **Review by:** another model family; person: has built payments

---
- **Suits:** nor this one
"""


def issue(number, suits="mid model", needs="run code", **more):
    more.setdefault("title", f"Issue {number}")
    body = BODY.replace("** mid model", f"** {suits}").replace("run code; web", needs)
    return {"number": number, "body": body, "labels": [], **more}


class Reading(unittest.TestCase):
    def test_all_lines(self):
        a = issues.read_advice(BODY)
        self.assertEqual((a.suits, a.needs, a.size), ("mid model", ["run code", "web"], "small"))
        self.assertEqual((a.start, a.run), (["`a.py`", "`b/` (the second part)"], ["`claim-check gate`"]))
        self.assertEqual(a.watch_out, "One thing: be careful; really.")
        self.assertEqual(a.review, ["another model family", "person: has built payments"])
        self.assertEqual(a.problems, [])

    def test_line_ends_of_the_website(self):
        self.assertEqual(issues.read_advice(BODY.replace("\n", "\r\n")), issues.read_advice(BODY))

    def test_other_ways_to_write_the_list(self):
        for old, new in (("### Who this suits", "## Who This Suits: ##"), ("- **", "* **"), ("- **", "  + **"), (":**", "**:")):
            self.assertEqual(issues.read_advice(BODY.replace(old, new)), issues.read_advice(BODY), new)

    def test_nothing_to_run_and_nobody(self):
        a = issues.read_advice(BODY.replace("`claim-check gate`", "nothing to run").replace(
            "another model family; person: has built payments", "nobody needed"))
        self.assertEqual((a.run, a.review, a.problems), ([], [], []))

    def test_no_advice(self):
        for body in (None, "", "Who this suits: everyone", "- **Suits:** mid model"):
            self.assertIsNone(issues.read_advice(body))

    def test_mistakes_are_named(self):
        for old, new, wanted in (("mid model", "claude", "suits must be"), ("** small", "** tiny", "size must be"),
                                 ("person: has", "friend: has", "review by must"), ("- **Size:** small\n", "", "size is missing"),
                                 ("**Size:** small", "**Colour:** red", "unknown line"),
                                 ("- **Run:**", "- **Suits:** person\n- **Run:**", "suits is given twice")):
            a = issues.read_advice(BODY.replace(old, new))
            self.assertIn(wanted, "; ".join(a.problems))

    def test_the_example_in_the_guide_and_the_form(self):
        guide = (ROOT / "docs/pick-an-issue.md").read_text("utf-8")
        self.assertEqual(issues.read_advice(guide).problems, [])
        form = (ROOT / ".github/ISSUE_TEMPLATE/work.yml").read_text("utf-8")
        self.assertIn("label: Who this suits", form)
        for name in issues.FIELDS:
            self.assertIn(f"- **{name.capitalize()}:**", form)

    def test_the_labels_exist(self):
        labels = (ROOT / "tools/setup_repository.sh").read_text("utf-8")
        for level in issues.LEVELS:
            self.assertIn(f"\nsuits: {level}|", labels)
        self.assertIn("\nlooks done|", labels)


class Choosing(unittest.TestCase):
    def numbers(self, *a, **k):
        return [r["number"] for r in issues.choose(*a, **k)]

    def test_what_suits_you(self):
        them = [issue(1, "small model"), issue(2), issue(3, "top model"), issue(4, "person")]
        self.assertEqual(self.numbers(them, "small model"), [1])
        self.assertEqual(self.numbers(them, "mid model"), [1, 2])
        self.assertEqual(self.numbers(them, "top model"), [1, 2, 3])
        self.assertEqual(self.numbers(them, "person"), [1, 2, 3, 4])
        self.assertEqual(self.numbers(them), [1, 2, 3, 4])

    def test_what_you_do_not_have(self):
        them = [issue(1), issue(2, needs="web"), issue(3, needs="run code for the second part")]
        self.assertEqual(self.numbers(them, without=("Run Code",)), [2, 3])

    def test_taken_finished_and_pull_requests(self):
        them = [issue(1, assignees=[{"login": "ann"}]), issue(2, labels=[{"name": "looks done"}]), issue(3, pull_request={}),
                issue(4, pull_request={"url": "x"}), {"number": 5, "title": "New", "body": None}, issue(6, state="closed")]
        self.assertEqual(self.numbers(them), [3, 5])
        self.assertEqual([r["state"] for r in issues.choose(them, everything=True)], ["assigned", "looks done", "not assigned", "not assigned"])
        self.assertEqual(self.numbers(them, "small model", everything=True), [5])

    def test_label_and_list_disagree(self):
        row = issues.choose([issue(1, labels=[{"name": "suits: person"}])])[0]
        self.assertEqual(row["problems"], ["the label says person, the list says mid model"])

    def test_a_label_without_a_list(self):
        only_label = {"number": 5, "title": "t", "body": "Text", "labels": [{"name": "suits: person"}]}
        self.assertEqual(issues.choose([only_label], suits="small model"), [])
        self.assertIn("has no list", issues.as_text(issues.choose([only_label])))

    def test_odd_data_does_not_crash(self):
        for body in (3, [], {}, None, True):
            for labels in (3, "x", None, [3, {}, {"name": None}]):
                issues.as_text(issues.choose([issue(1, body=body, labels=labels, assignees=body)], "person", ("web",), True))

    def test_pages(self):
        self.assertEqual(self.numbers([[issue(1)], [issue(2)]]), [1, 2])

    def test_a_title_can_not_write_to_the_terminal(self):
        text = issues.as_text(issues.choose([issue(1, title="a\x1b[2Jb\nc")]))
        self.assertIn("#1 a [2Jb c\n", text)

    def test_command(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "issues.json"
            for text, code in ((json.dumps([issue(1), issue(2, "person")]), 0), ("{", 2), ('{"message": "Not Found"}', 2), ("[]", 0), ("[" * 100_000, 2), ("9" * 5000, 2)):
                file.write_text(text)
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main(["issues", str(file), "--suits", "top model"]), code)
                if "Issue 1" in text:
                    self.assertIn("#1 Issue 1", out.getvalue())
                    self.assertNotIn("#2", out.getvalue())


if __name__ == "__main__":
    unittest.main()
