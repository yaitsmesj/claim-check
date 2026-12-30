"""Every intent in the library has to pass its own gate, and the gate has to be able to say no."""
import shutil
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from claim_check.catalog import CatalogError, lint, lint_pack, load_catalog, load_pack, load_plain_words, undefined_words
from claim_check.gate import gate

CATALOG = load_catalog()


class Library(unittest.TestCase):
    def test_gate(self):
        for name, intent in CATALOG.items():
            with self.subTest(name):
                problems, counts = gate(intent, CATALOG)
                self.assertEqual(problems, [])
                self.assertEqual(counts["caught"], counts["bugs"])
                self.assertGreaterEqual(counts["bugs"], 3)

    def test_packs(self):
        for pack in CATALOG.packs.values():
            self.assertEqual(lint_pack(pack, CATALOG.packs["core"]), [])


class Refusals(unittest.TestCase):
    def problems(self, name="core/round-trip-equal", **changes):
        return " / ".join(lint(replace(CATALOG[name], **changes), CATALOG, CATALOG.terms_for(name), load_plain_words()))

    def test_definitions(self):
        good = CATALOG["core/round-trip-equal"].sentence
        for wanted, changes in {
            "vague words in the sentence: respected": {"sentence": good + " and is respected"},
            "no definition: frobnicated": {"sentence": good + " frobnicated"},
            "no such argument": {"sentence": good + " {nothing}"},
            "never mentions it": {"sentence": "For each input in {inputs}, {write} returns a value."},
            "not_checked is empty": {"not_checked": []},
            "suggest_when is empty": {"suggest_when": []},
            "status must be": {"status": "great"},
            "two named human reviewers": {"status": "reviewed", "reviewers": ["ann", "ann"]},
            "sabotage is empty": {"sabotage": {}},
            "not a known sabotage": {"sabotage": {"inputs": "junk"}},
            "id must look like": {"id": "Round Trip"},
            "check.py is missing": {"folder": Path("/nowhere")},
            "kind must be one of": {"args": {**CATALOG["core/round-trip-equal"].args, "x": {"kind": "y", "meaning": "z"}}},
            "say what it means": {"args": {**CATALOG["core/round-trip-equal"].args, "x": {"kind": "list", "default": []}}},
        }.items():
            with self.subTest(wanted):
                self.assertIn(wanted, self.problems(**changes))
        self.assertEqual(self.problems(status="reviewed", reviewers=["ann", "bo"]), "")

    def test_made_of_others(self):
        for wanted, changes in {
            "needs its own check of the whole": {"whole": ""},
            "do not exist": {"includes": ["core/nothing"]},
            "only one level": {"includes": ["core/setting-defined"]},
            "which this intent does not ask for": {"includes": ["core/output-parses"]},
        }.items():
            with self.subTest(wanted):
                self.assertIn(wanted, self.problems("core/setting-defined", **changes))

    def test_undefined_words(self):
        self.assertEqual(undefined_words("the red {fox} box", {"box": "x"}, {"the"}), ["red"])

    def _copy(self, name):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        shutil.copytree(CATALOG[name].folder, folder / "copy")
        return replace(CATALOG[name], folder=folder / "copy")

    def test_gate_catches_a_check_that_never_fails(self):
        intent = self._copy("core/round-trip-equal")
        (intent.folder / "check.py").write_text("def check(ctx, write, read, inputs):\n    ctx.case()\n")
        problems, counts = gate(intent, CATALOG)
        self.assertEqual(counts["caught"], 0)
        self.assertTrue(any("was not caught" in p for p in problems))
        self.assertTrue(any("not connected" in p for p in problems))

    def test_gate_catches_a_check_that_always_fails(self):
        intent = self._copy("core/round-trip-equal")
        (intent.folder / "check.py").write_text("def check(ctx, write, read, inputs):\n    ctx.fail('no')\n")
        self.assertTrue(any("good example" in p for p in gate(intent, CATALOG)[0]))

    def test_gate_catches_a_check_that_changes_its_mind(self):
        intent = self._copy("core/round-trip-equal")
        (intent.folder / "check.py").write_text(
            "import itertools\nruns = itertools.count()\n\n\ndef check(ctx, write, read, inputs):\n"
            "    ctx.case()\n    if next(runs) % 3 == 2:\n        ctx.case()\n")
        self.assertTrue(any("different answers" in p or "not connected" in p for p in gate(intent, CATALOG)[0]))

    def test_gate_counts_examples(self):
        intent = self._copy("core/round-trip-equal")
        (intent.folder / "examples.py").write_text("def good():\n    return []\n\n\ndef bugs():\n    return []\n")
        problems = " ".join(gate(intent, CATALOG)[0])
        self.assertIn("at least 2 good", problems)
        self.assertIn("at least 3 planted", problems)

    def test_gate_accepts_a_known_miss_until_it_is_caught(self):
        intent = self._copy("cache/value-expires")
        file = intent.folder / "examples.py"
        plain = file.read_text("utf-8")
        for bug, problem in [("keeps first lifetime", None), ("never expires", "move it from missed() to bugs()")]:
            file.write_text(plain + f"\n\ndef missed():\n    yield {bug!r}, Cache({bug!r}).args(*NAMES)\n", "utf-8")
            problems, counts = gate(intent, CATALOG)
            self.assertEqual(counts["missed"], 1)
            self.assertIn(problem, problems[0]) if problem else self.assertEqual(problems, [])

    def test_packs_with_problems(self):
        core = CATALOG.packs["core"]
        self.assertIn("vague", " ".join(lint_pack(replace(core, terms={"x": "Something correct."}), core)))
        self.assertIn("itself a vague", " ".join(lint_pack(replace(core, terms={"valid": "Yes."}), core)))
        other = replace(CATALOG.packs["cache"], terms={"equal": "Almost."}, intents={})
        self.assertIn("already has a meaning", " ".join(lint_pack(other, core)))
        self.assertIn("no intents", " ".join(lint_pack(other, core)))

    def test_wrong_id_and_double_pack(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        shutil.copytree(CATALOG.packs["cache"].folder, folder / "cache")
        with self.assertRaises(CatalogError):
            load_catalog((folder / "cache",))
        (folder / "cache" / "pack.toml").write_text(
            (folder / "cache" / "pack.toml").read_text().replace('"cache"', '"other"', 1))
        with self.assertRaises(CatalogError):
            load_pack(folder / "cache")

    def test_fingerprint_follows_the_files(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        shutil.copytree(CATALOG.packs["cache"].folder, folder / "cache")
        same = load_pack(folder / "cache").fingerprint
        self.assertEqual(same, CATALOG.packs["cache"].fingerprint)
        with open(folder / "cache" / "value-expires" / "check.py", "a") as f:
            f.write("\n# changed\n")
        self.assertNotEqual(load_pack(folder / "cache").fingerprint, same)

    def test_a_bigger_intent_has_the_defaults_of_its_parts(self):
        catalog = load_catalog()
        for intent in catalog.values():
            for part in [catalog[i] for i in [*intent.includes, intent.whole] if i]:
                for name, info in intent.args.items():
                    if name in part.args:
                        with self.subTest(intent.id, part=part.id, argument=name):
                            self.assertEqual(info.get("default"), part.args[name].get("default"))


if __name__ == "__main__":
    unittest.main()
