"""Runs whole claims files, the way a user does."""
import contextlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from claim_check.cli import main
from claim_check.inputs import BadInputs, make_inputs
from claim_check.steps import last
from claim_check.targets import BadTarget, make_target

ROOT = Path(__file__).parent.parent
CODE = '''
import logging, os, subprocess, sys, time
def upper(s): return s.upper()
def crash(s): raise KeyError(s)
import subprocess
def starts(s): keep(subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])); return s
def starts_and_waits(s): starts(s); time.sleep(30)
def keep(p): open("started.txt", "a").write(f"{p.pid} ")
def looks_like_a_pass(s): raise KeyError("x\\n[PASS] all of it\\x1b[2K<b>|")
def die(s): os._exit(3)
def slow(s): time.sleep(30)
def noisy(s): print("hello", s); return s
def gives_up(s): print("this is not filled in", file=sys.__stderr__, flush=True); os._exit(3)
async def later(s): raise KeyError(s)
def piece(s): raise KeyError(s); yield s
def lazy(s): return map(crash, [s])
log = logging.getLogger("own"); log.propagate = False; log.addHandler(logging.StreamHandler())
def own_logger(s): log.error(s)
def other_program(s): subprocess.run([sys.executable, "-c", "import sys; print(sys.argv[1])", s])
'''


def call(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


def is_running(pid):
    if os.name == "nt":
        return str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return state != "" and not state.startswith("Z")  # Z: ended, and only its number is left


class Files(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        (self.folder / "code_under_test.py").write_text(CODE)

    def claims(self, text, name="claims.toml"):
        (self.folder / name).write_text(text)
        return self.folder / name

    def one(self, target, extra=""):
        return self.claims(f'{extra}\n[[claim]]\nintent = "core/only-listed-errors"\nabout = "it"\n'
                           f'target = {target}\ninputs = ["a", "b"]\n')

    def run_one(self, target, *options, extra=""):
        code, out, _ = call("run", self.one(target, extra), "--format", "json", *options)
        return code, json.loads(out)["claims"][0]


class Run(Files):
    def test_verdicts_and_exit_codes(self):
        for name, code, verdict in [("upper", 0, "passed"), ("noisy", 0, "passed"), ("crash", 1, "failed"),
                                    ("die", 2, "could not run"), ("missing", 2, "could not run")]:
            with self.subTest(name):
                got, row = self.run_one(f'"python:code_under_test:{name}"')
                self.assertEqual((got, row["verdict"]), (code, verdict))
        self.assertEqual(self.run_one('"python:code_under_test:upper"')[1]["cases"], 2)

    def test_failing_input_on_different_terminal_encodings(self):
        path = self.one('"python:code_under_test:crash"')
        path.write_text(path.read_text().replace('["a", "b"]', '["é日"]'), encoding="utf-8")
        for style in ("text", "markdown"):
            for encoding, expected in [("ascii", r"\xe9\u65e5"), ("cp1252", r"é\u65e5"), ("utf-8", "é日")]:
                with self.subTest(style=style, encoding=encoding):
                    env = dict(os.environ, LC_ALL="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0",
                               PYTHONIOENCODING=encoding)
                    p = subprocess.run([sys.executable, "-m", "claim_check", "run", str(path),
                                        "--format", style], capture_output=True, env=env)
                    self.assertEqual(p.returncode, 1)
                    self.assertNotIn(b"Traceback", p.stderr)
                    self.assertIn(expected, p.stdout.decode(encoding))
                    self.assertIn(b"1 failed", p.stdout)

    def running(self):
        """The programs that a claim started and that still run. A moment is allowed for them to end."""
        for _ in range(50):
            alive = [pid for pid in (self.folder / "started.txt").read_text().split() if is_running(int(pid))]
            if not alive:
                break
            time.sleep(0.1)
        return alive

    @unittest.skipIf(os.name == "nt", "Windows can't find what an ended process started")
    def test_nothing_keeps_running(self):
        started = time.monotonic()
        self.assertEqual(self.run_one('"python:code_under_test:starts"', "--timeout", "30")[1]["verdict"], "passed")
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual(self.running(), [])

    def test_nothing_keeps_running_after_the_time_limit(self):
        self.assertIn("2 seconds", self.run_one('"python:code_under_test:starts_and_waits"', "--timeout", "2")[1]["detail"])
        self.assertEqual(self.running(), [])

    @unittest.skipIf(os.name == "nt", "signals are different on Windows")
    def test_nothing_keeps_running_after_a_stop(self):
        for how in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(how):
                (self.folder / "started.txt").unlink(missing_ok=True)
                process = subprocess.Popen(
                    [sys.executable, "-m", "claim_check", "run", self.one('"python:code_under_test:starts_and_waits"')],
                    cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for _ in range(100):
                    if (self.folder / "started.txt").exists():
                        break
                    time.sleep(0.1)
                process.send_signal(how)
                self.assertNotEqual(process.wait(15), 0)
                self.assertEqual(self.running(), [])

    def test_a_module_called_claim_check_is_not_in_the_way(self):
        (self.folder / "claim_check.py").write_text("")
        self.assertEqual(self.run_one('"python:code_under_test:upper"')[0], 0)

    def test_text_from_the_code_can_not_look_like_the_report(self):
        path = self.one('"python:code_under_test:looks_like_a_pass"')
        out = call("run", path)[1]
        self.assertNotIn("\n[PASS]", out)
        self.assertNotIn("\x1b", out)
        table = [line for line in call("run", path, "--format", "markdown")[1].splitlines() if line.startswith("| failed")]
        self.assertEqual(len(table), 1)
        self.assertNotIn("<b>", table[0])
        self.assertEqual(len(re.findall(r"(?<!\\)\|", table[0])), 4)

    def test_files_from_windows(self):
        text = self.one('"python:code_under_test:upper"').read_text().replace("\n", "\r\n")
        for coding in ("utf-8-sig", "utf-16"):
            (self.folder / "w.toml").write_bytes(text.encode(coding))
            self.assertEqual(call("run", self.folder / "w.toml")[0], 0, coding)
        (self.folder / "w.toml").write_bytes(b"\xff\x00\x01")
        code, _, err = call("run", self.folder / "w.toml")
        self.assertEqual(code, 2)
        self.assertIn("not a UTF-8 text file", err)

    def test_odd_values_do_not_stop_the_whole_run(self):
        for target in ("{ command = 5 }", '{ generate = "text", also = 5 }', '{ command = "ls" }'):
            with self.subTest(target):
                self.assertEqual(self.run_one(target)[1]["verdict"], "could not run")
        for limit in ("0", "-1", "nan", "inf"):
            self.assertEqual(call("run", self.one('"python:code_under_test:upper"'), "--timeout", limit)[0], 2, limit)

    def test_time_limit(self):
        code, row = self.run_one('"python:code_under_test:slow"', "--timeout", "1")
        self.assertEqual((code, row["verdict"]), (2, "could not run"))
        self.assertIn("no answer after 1", row["detail"])

    def test_report_says_what_was_looked_at(self):
        row = self.run_one('"python:code_under_test:upper"')[1]
        self.assertRegex(row["touched"][0], r"code_under_test\.py:3 \([0-9a-f]{12}\)")
        self.assertRegex(row["pack"], r"core [0-9a-f]{12}")
        self.assertIn("code_under_test:upper", row["sentence"])

    def test_gaps_are_always_shown(self):
        gaps = 'no_check = ["speed"]\nleft_to_you = ["colour"]\n'
        path = self.one('"python:code_under_test:upper"', gaps)
        for style in ("text", "markdown"):
            code, out, _ = call("run", path, "--format", style)
            self.assertEqual(code, 0)
            self.assertIn("- speed", out)
            self.assertIn("- colour", out)
            self.assertIn("1 passed, 0 failed, 0 could not run, 1 with no check, 1 left to you", out)
        self.assertEqual(call("run", path, "--strict")[0], 2)
        self.assertEqual(call("run", self.claims('no_check = ["speed"]'))[0], 2)

    def test_bad_file(self):
        code, out, err = call("run", self.claims("[[claim]]\nintent = 'nope'\n"))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("nope", err)
        self.assertEqual(call("run", self.folder / "none.toml")[0], 2)

    def test_commands(self):
        py = json.dumps(sys.executable)
        for script, code, verdict in [("print(input())", 0, "passed"), ("raise SystemExit(4)", 1, "failed"),
                                      ("import os; os.kill(os.getpid(), 9)", 1, "failed")]:
            got, row = self.run_one(f"{{ command = [{py}, \"-c\", {json.dumps(script)}] }}")
            self.assertEqual((got, row["verdict"]), (code, verdict), script)
        self.assertEqual(self.run_one('{ command = ["no-such-program-here"] }')[1]["verdict"], "could not run")

    def test_json_command_and_session(self):
        double = make_target({"command": [sys.executable, "-c", "import json; print(json.dumps(2 * json.loads(input())))"],
                              "json": True})
        self.assertEqual(double.call(4).value, 8)
        counter = ("import json,sys\nn=0\nfor l in sys.stdin:\n d=json.loads(l); n+=1\n"
                   " print(json.dumps({'error':'E','message':'m'} if d['call']=='bad' else {'value':[n,d['args']]}),flush=True)")
        good, bad = (make_target({"session": [sys.executable, "-c", counter], "call": c}) for c in ("ok", "bad"))
        self.assertEqual(good.call("x").value, [1, ["x"]])
        self.assertEqual(bad.call().errors, ("E",))
        self.assertEqual(good.call().value, [3, []])

    def test_environment_is_put_back(self):
        import os
        target = make_target(lambda: os.environ.get("SC_TEST"))
        self.assertEqual(target.call(env={"SC_TEST": "1"}).value, "1")
        self.assertNotIn("SC_TEST", os.environ)
        os.environ["SC_TEST"] = "old"
        self.addCleanup(os.environ.pop, "SC_TEST")
        self.assertIsNone(target.call(env={"SC_TEST": None}).value)
        self.assertEqual(os.environ["SC_TEST"], "old")

    def test_bad_targets_and_inputs(self):
        for spec in ("nothing", "python:json", "python:json:__name__", {"command": []}, {"command": ["a"], "x": 1},
                     {"command": ["a"], "timeout": -1}, {"command": ["a"], "timeout": "x"}, {"command": ["a"], "json": "no"},
                     {"session": ["a"]}, 5):
            self.assertRaises(BadTarget, make_target, spec)
        for spec in ("x", {}, {"generate": "x"}, {"generate": "text", "count": 0}, {"generate": "text", "count": True},
                     {"generate": "text", "seed": "a"}, {"generate": "text", "x": 1}, {"generate": "text", "also": 1}):
            self.assertRaises(BadInputs, make_inputs, spec)

    def test_inputs_repeat(self):
        for kind in ("text", "integers", "json", "json-objects", "text-records"):
            spec = {"generate": kind, "count": 60, "seed": 3, "also": ["mine"]}
            self.assertEqual(repr(make_inputs(spec)), repr(make_inputs(spec)))
            self.assertEqual(len(make_inputs(spec)), 61)
            self.assertNotEqual(repr(make_inputs(spec)), repr(make_inputs({**spec, "seed": 4})))


class StartedPrograms(Files):
    """A program that a claim starts must see what it would see without claim-check, and no more."""

    # Says what it finds, as a command and as a session. -S leaves out the packages of the Python that runs it, so that it
    # stands for another environment, where claim-check is not installed.
    PROGRAM = """
import importlib.util, json, os, sys
def answer(name):
    return [bool(importlib.util.find_spec(name)), os.environ.get("PYTHONPATH", "not set")]
if "session" in sys.argv:
    for line in sys.stdin: print(json.dumps({"value": answer(*json.loads(line)["args"])}), flush=True)
else:
    print(json.dumps(answer(json.loads(sys.stdin.read()))))
"""

    def setUp(self):
        super().setUp()
        (self.folder / "tools").mkdir()
        self.program = self.folder / "tools" / "program.py"
        self.program.write_text(self.PROGRAM)
        self.python = [sys.executable, "-S", str(self.program)]
        (self.folder / "starts.py").write_text(
            f"import json, subprocess\ndef program(name):\n    done = subprocess.run({self.python!r}, input=json.dumps(name), "
            "capture_output=True, text=True, check=True)\n    return json.loads(done.stdout)\n")

    def seen(self, answers):
        """Checks what each kind of started program answers: {name of a module: [is it found, PYTHONPATH]}."""
        examples = json.dumps([[name, answer] for name, answer in answers.items()])
        targets = {"command": f"{{ command = {json.dumps(self.python)}, json = true }}",
                   "session": f'{{ session = {json.dumps([*self.python, "session"])}, call = "answer" }}',
                   "function": '"python:starts:program"'}
        for kind, target in targets.items():
            with self.subTest(kind):
                code, out, _ = call("run", self.claims(
                    f'[[claim]]\nintent = "core/listed-results"\nabout = "x"\ntarget = {target}\n'
                    f'examples = {examples}\nsource = "a run without claim-check"\n'))
                self.assertEqual(code, 0, out)

    def test_they_do_not_see_the_packages_of_claim_check(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("PYTHONPATH", None)
            self.seen({"claim_check": [False, "not set"], "json": [True, "not set"]})

    def test_they_get_the_python_path_of_the_user(self):
        own = self.folder / "own"
        own.mkdir()
        (own / "only_here.py").write_text("")
        path = os.pathsep.join([str(own), "a folder"])
        with mock.patch.dict(os.environ, PYTHONPATH=path):
            self.seen({"claim_check": [False, path], "only_here": [True, path]})
            (self.folder / "uses_it.py").write_text("import only_here\ndef same(s): return s\n")
            self.assertEqual(self.run_one('"python:uses_it:same"')[0], 0)

    def test_two_versions_of_a_library_stay_two(self):
        """Next to claim-check is a third version. Both programs used to load that one, and so they gave the same answers."""
        shutil.copytree(ROOT / "claim_check", self.folder / "env" / "claim_check", ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("env", "old", "new"):
            (self.folder / name).mkdir(exist_ok=True)
            (self.folder / name / "library.py").write_text(f"version = {name!r}\n")
        self.program.write_text("import json, sys\nsys.path.append(sys.argv[1])\nimport library\n"
                                "for line in sys.stdin: print(json.dumps({'value': library.version}), flush=True)\n")
        before, after = (json.dumps([*self.python, str(self.folder / name)]) for name in ("old", "new"))
        path = self.claims('[[claim]]\nintent = "core/same-output-as-before"\nabout = "x"\ninputs = ["a"]\n'
                           f'before = {{ session = {before}, call = "x" }}\nafter = {{ session = {after}, call = "x" }}\n')
        done = subprocess.run([sys.executable, "-m", "claim_check", "run", str(path)], cwd=self.folder / "env",
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("'old'", done.stdout)
        self.assertIn("'new'", done.stdout)


class Connection(Files):
    def test_a_check_that_is_not_connected_does_not_pass(self):
        """The code fits every answer the check looks for only because the check never gets that far."""
        made = self.folder / "mine"
        call("new", made)
        call("new", made, "always-fine")
        (made / "always-fine" / "check.py").write_text("def check(ctx, target, inputs):\n    ctx.case()\n")
        path = self.claims('packs = ["mine"]\n[[claim]]\nintent = "mine/always-fine"\nabout = "it"\n'
                           'target = "python:code_under_test:upper"\ninputs = ["a"]\n')
        code, out, _ = call("run", path)
        self.assertEqual(code, 2)
        self.assertIn("not connected", out)

    def test_a_check_that_was_never_tested_does_not_pass(self):
        made = self.folder / "mine"
        call("new", made)
        call("new", made, "never-tested")
        (made / "never-tested" / "check.py").write_text("def check(ctx, target, inputs):\n    ctx.case()\n")
        intent = made / "never-tested" / "intent.toml"
        intent.write_text(intent.read_text().replace('target = "junk"\n', ""))
        path = self.claims('packs = ["mine"]\n[[claim]]\nintent = "mine/never-tested"\nabout = "it"\n'
                           'target = "python:code_under_test:upper"\ninputs = ["a"]\n')
        code, out, _ = call("run", path)
        self.assertEqual(code, 2)
        self.assertIn("sabotage", out)

    def test_code_that_has_not_run_yet_does_not_pass(self):
        for name in ("later", "piece", "lazy"):
            with self.subTest(name):
                code, row = self.run_one(f'"python:code_under_test:{name}"')
                self.assertEqual((code, row["verdict"]), (2, "could not run"))
                self.assertIn("Point to a function", row["detail"])

    def test_all_printed_text_is_seen(self):
        for name in ("own_logger", "other_program", "noisy"):
            path = self.claims('[[claim]]\nintent = "core/secret-not-in-output"\nabout = "it"\n'
                               f'target = "python:code_under_test:{name}"\ninputs = ["my SECRET"]\n')
            with self.subTest(name):
                self.assertEqual(call("run", path)[0], 1)

    def test_answers_that_are_not_text_stay_different(self):
        def prints(data):
            return make_target({"command": [sys.executable, "-c", f"import sys; sys.stdout.buffer.write({data!r})"]}).call("")
        self.assertEqual(prints(b"\xff").value, b"\xff")
        self.assertNotEqual(prints(b"\xff").value, prints(b"\xfe").value)
        self.assertEqual(prints("é".encode()).value, "é")

    def test_listed_results(self):
        (self.folder / "answers.py").write_text(
            "def pair(n): return (n, n)\ndef some(n): return {n, 0}\ndef third(n): return n / 3\n"
            "def maybe(n): return n or None\ndef add(v): return v.pop() + v.pop()\ndef two(n): return 2\n")
        for name, examples, source, code, words in [
            ("maybe", '[[0, "<none>"], [1, 1]]', "it", 0, ""),
            ("add", "[[[1, 2], 3], [[0, -1], -1]]", "it", 0, ""),
            ("add", "[[[1, 2], 3], [[0, -1], 1]]", "the request", 1, "input [0, -1] gave -1, not 1. Source of that result: the request"),
            ("maybe", '[[1, 1], [0, "nothing"]]', "it", 1, "gave None, not 'nothing'"),
            ("add", "[[[1, 2], 3], [[1], 1]]", "it", 1, "gave IndexError"),
            ("two", "[[1, 2], [2, 2]]", "it", 2, "at least two different results"),
            ("two", "[[1, 2], [2]]", "it", 2, "as pairs"),
            ("add", "[[[1, 2], 3], [[0, 0], 0]]", " ", 2, "where the results come from"),
            # A claims file has no tuple and no set, and 1/3 has no last digit. That is no pass, and no mistake in the code.
            ("pair", "[[1, [1, 1]], [2, [2, 2]]]", "it", 2, "list(...)"),
            ("some", "[[1, [0, 1]], [2, [0, 2]]]", "it", 2, "sorted(...)"),
            ("third", "[[1, 0.3333333333], [3, 1.0]]", "it", 2, "round(..., 6)"),
            # A real mistake is still a failure, also after one of those.
            ("pair", "[[1, [1, 1]], [2, [2, 3]]]", "it", 1, "gave (2, 2), not [2, 3]"),
            ("some", "[[1, [0, 1]], [2, [0, 3]]]", "it", 1, "not [0, 3]"),
            ("third", "[[1, 0.3333], [3, 1.0]]", "it", 1, "not 0.3333"),
        ]:
            with self.subTest(name, examples=examples):
                got, out, _ = call("run", self.claims(
                    f'[[claim]]\nintent = "core/listed-results"\nabout = "x"\ntarget = "python:answers:{name}"\n'
                    f'examples = {examples}\nsource = "{source}"\n'))
                self.assertEqual(got, code, out)
                self.assertIn(words, out)

    def test_the_last_words_of_a_program_are_shown(self):
        self.assertIn("not filled in", self.run_one('"python:code_under_test:gives_up"')[1]["detail"])

    def test_empty_lists_do_not_pass(self):
        path = self.claims('[[claim]]\nintent = "core/only-listed-errors"\nabout = "it"\n'
                           'target = "python:code_under_test:upper"\ninputs = []\n')
        self.assertEqual(call("run", path)[0], 2)


class Commands(Files):
    def test_examples(self):
        self.assertEqual(call("run", ROOT / "examples/python-cache/claims.toml")[0], 0)
        if shutil.which("node"):
            code, out, _ = call("run", ROOT / "examples/node-payments/claims.toml")
            self.assertEqual(code, 1)
            self.assertIn("a refund of 201 was accepted", out)

    def test_self(self):
        self.assertEqual(call("run", ROOT / "self/claims.toml")[0], 0)

    def start(self, what, language):
        here = os.getcwd()
        os.chdir(self.folder)
        try:
            return call("start", what, "--adapter", language)
        finally:
            os.chdir(here)

    def test_start_writes_an_adapter_that_cannot_pass_unfinished(self):
        languages = {"python": "my_adapter.py", **({"node": "my_adapter.mjs"} if shutil.which("node") else {})}
        for language, name in languages.items():
            for what in ["cache", "payments", "failures", "core/listed-input-refused"]:
                with self.subTest(what, language=language):
                    code, out, _ = self.start(what, language)
                    self.assertEqual(code, 0)
                    self.assertIn(name, out)
                    file = self.folder / "claims.toml"
                    # A refusal is a good answer here, so an unfinished function must not look like one.
                    file.write_text(file.read_text("utf-8").replace(" = []", ' = ["a", "b"]'), "utf-8")
                    code, out, _ = call("run", file, "--format", "json")
                    self.assertEqual(code, 2)
                    self.assertEqual({c["verdict"] for c in json.loads(out)["claims"]}, {"could not run"})
                    self.assertIn("is not filled in yet", out)
                    self.assertNotIn("the check itself broke", out)
                    file.unlink()
                    (self.folder / name).unlink()

    def test_the_guide_for_agents_is_true(self):
        page = (ROOT / "docs/for-agents.md").read_text("utf-8")
        shown = json.loads(re.search(r"```json\n(.*?)```", page, re.S)[1])
        _, out, _ = call("run", ROOT / "examples/python-cache/claims.toml", "--format", "json")
        real = json.loads(out)
        self.assertEqual(set(shown), set(real))
        row = real["claims"][0]
        self.assertLessEqual(set(shown["claims"][0]), set(row))
        for name in set(row) - set(shown["claims"][0]):
            self.assertIn(f"`{name}`", page)
        for name in set(re.findall(r"`([a-z]+/[a-z-]+)`", page)) - {"yaitsmesj/claim-check"}:
            self.assertEqual(call("show", name)[0], 0, name)
        for line in re.findall(r"^ *(claim-check start .*)$", page, re.M):
            os.chdir(self.folder)
            self.addCleanup(os.chdir, ROOT)
            self.assertEqual(call(*line.split()[1:])[0], 0, line)

    def test_start_refuses_what_a_node_adapter_cannot_show(self):
        for what in ["core/input-unchanged", "core/secret-not-in-output", "core/login-required"]:
            code, _, err = self.start(what, "node")
            self.assertEqual(code, 2)
            self.assertIn("can't use a node adapter", err)
        self.assertEqual(self.start("core/setting-defined", "node")[0], 0)
        self.assertIn('\ngiven_as = "argument"', (self.folder / "claims.toml").read_text("utf-8"))

    def test_an_answer_that_a_program_cannot_give_is_not_a_pass(self):
        echo = self.folder / "echo.py"
        echo.write_text("import json, sys\nfor line in sys.stdin: print(json.dumps({'value': None}), flush=True)\n")
        target = json.dumps([sys.executable, str(echo)])
        for intent, inputs in [("input-unchanged", "[[2, 1]]"), ("secret-not-in-output", '["SECRET"]')]:
            file = self.claims(f'[[claim]]\nintent = "core/{intent}"\nabout = "x"\n'
                               f'target = {{ session = {target}, call = "x" }}\ninputs = {inputs}\n')
            self.assertEqual(call("run", file)[0], 2)

    def test_a_mistake_in_the_adapter_is_not_a_refusal(self):
        (self.folder / "broken.py").write_text("def f(*a): return not_there(*a)\ndef g(*a): return not_there(*a)\n")
        head = '[[claim]]\nabout = "x"\n'
        for text in ['intent = "core/setting-unknown-refused"\nread = "python:broken:f"\nname = "A"\nunknown = ["x"]\n'
                     'fallback = "off"\n',
                     'intent = "core/same-output-as-before"\nbefore = "python:broken:f"\nafter = "python:broken:g"\n'
                     'inputs = ["a"]\n']:
            code, out, _ = call("run", self.claims(head + text))
            self.assertEqual(code, 2, out)
            self.assertIn("is the adapter right?", out)

    def test_start_names_the_extra_pack(self):
        # A copy with its own name, because the example itself may be installed.
        pack = shutil.copytree(ROOT / "examples/own-pack/claim_check_web_text", self.folder / "mine")
        for file in pack.rglob("*.toml"):
            file.write_text(file.read_text("utf-8").replace("web-text", "my-text"), "utf-8")
        out = call("--pack", pack, "start", "my-text/slug-plain-characters")[1]
        self.assertIn(f'packs = ["{pack.as_posix()}"]', out)

    def test_start_shares_a_function_only_for_the_same_job(self):
        out = call("start", "cache", "signin", "core/sorted-by", "core/filter-exact")[1]
        names = re.findall(r'= "python:my_adapter:(\w+)"', out)
        self.assertEqual((names.count("cache_read"), names.count("signin_read"), names.count("read")), (1, 1, 0))
        self.assertEqual({n for n in names if n.endswith("target")}, {"sorted_by_target", "filter_exact_target"})
        self.assertGreater(names.count("sign_up"), 1)
        self.assertTrue(out.isascii())
        self.assertNotIn("signin_", call("start", "signin")[1])

    def test_same_output_could_not_run_when_nothing_returns_a_value(self):
        (self.folder / "never.py").write_text(
            "def never(x):\n    raise NotImplementedError\n"
            "def refuse_text(x):\n"
            "    if isinstance(x, str):\n        raise ValueError('text')\n"
            "    return x\n")
        head = '[[claim]]\nabout = "x"\nintent = "core/same-output-as-before"\n'
        code, out, _ = call("run", self.claims(
            head + 'before = "python:never:never"\nafter = "python:never:never"\ninputs = [1, 2, 3]\n'))
        self.assertEqual(code, 2, out)
        self.assertIn("no input gave a value on either side", out)
        code, out, _ = call("run", self.claims(
            head + 'before = "python:never:refuse_text"\nafter = "python:never:refuse_text"\n'
            'inputs = [1, "a", 2]\n'))
        self.assertEqual(code, 0, out)

    def test_code_that_refuses_with_unusual_errors_still_passes(self):
        (self.folder / "strict.py").write_text(
            "import ast, os\nclass Mode: safe = 1\ndef mode(): return getattr(Mode, os.environ['A'])\n"
            "def old(s): return ast.dump(ast.parse(s))\nnew = old\n")
        head = '[[claim]]\nabout = "x"\n'
        for text in ['intent = "core/setting-unknown-refused"\nread = "python:strict:mode"\nname = "A"\n'
                     'unknown = ["sfae"]\nfallback = "off"\n',
                     'intent = "core/same-output-as-before"\nbefore = "python:strict:old"\nafter = "python:strict:new"\n'
                     'inputs = ["a", "a +"]\n']:
            code, out, _ = call("run", self.claims(head + text))
            self.assertEqual(code, 0, out)

    def test_show_explains_the_words_of_the_pack(self):
        self.assertNotIn("\n  request:", call("show", "payments/retry-charges-once")[1])
        self.assertIn("\n  request key:", call("show", "payments/retry-charges-once")[1])
        self.assertIn("\n  ends:", call("show", "signin/basic-sign-in")[1])

    def test_start_never_replaces_a_file(self):
        (self.folder / "my_adapter.py").write_text("mine")
        code, _, err = self.start("cache", "python")
        self.assertEqual((code, (self.folder / "my_adapter.py").read_text()), (2, "mine"))
        self.assertIn("already exists", err)
        self.assertFalse((self.folder / "claims.toml").exists())

    def test_suggest_reads_a_file_and_says_when_nothing_fits(self):
        request = self.folder / "REQUEST.md"
        request.write_text("Add a cache", "utf-8")
        self.assertIn("cache/basic-cache", call("suggest", request)[1])
        self.assertIn("use ordinary tests", call("suggest", "Make the logo bigger")[1])
        self.assertEqual(call("suggest", "a cache " * 5000 + "\0")[0], 0)
        for name in ("payments.md", "a request.MD"):
            self.assertIn("no file called", call("suggest", self.folder / name)[2])
        for words in ("import/export", "sign in/out"):
            self.assertEqual(call("suggest", words)[0], 0)
        # The parts of a bigger intent are named with it, not listed again.
        self.assertNotIn("\ncache/value-expires ", call("suggest", "Add a cache")[1])

    def test_a_message_says_when_steps_are_left_out(self):
        self.assertEqual(last(["a", "b"]), "a; b")
        self.assertIn("b; c (the last 2 of 3 steps", last(["a", "b", "c"], 2))

    def test_start_list_show_suggest(self):
        self.assertIn('intent = "cache/basic-cache"', call("start", "cache")[1])
        self.assertNotIn('intent = "cache/value-expires"', call("start", "cache")[1])
        self.assertEqual(call("start", "nothing")[0], 2)
        self.assertIn("payments/charge-and-refund", call("list")[1])
        self.assertIn("equal: Same type", call("show", "core/round-trip-equal")[1])
        self.assertEqual(call("show", "nothing")[0], 2)
        self.assertIn("payments/charge-and-refund", call("suggest", "build a payment system")[1])

    def test_new_pack_is_refused_until_it_is_finished(self):
        self.assertEqual(call("new", self.folder / "mine")[0], 0)
        self.assertEqual(call("new", self.folder / "mine", "my-check")[0], 0)
        self.assertEqual(call("new", self.folder / "mine", "my-check")[0], 2)
        code, out, _ = call("--pack", self.folder / "mine", "gate", "mine")
        self.assertEqual(code, 1)
        self.assertIn("no definition: todo", out)

    def test_compare(self):
        part = '[[claim]]\nintent = "core/{}"\nabout = "x"\n'
        whole = self.claims(part.format("setting-defined"), "a.toml")
        parts = self.claims("".join(part.format(f"setting-{p}") for p in (
            "value-used", "missing-default", "unknown-refused", "switches-back")), "b.toml")
        fewer = self.claims(part.format("setting-value-used"), "c.toml")
        self.assertEqual(call("compare", whole, parts)[0], 0)
        code, out, _ = call("compare", whole, fewer)
        self.assertEqual(code, 1)
        self.assertIn("DECIDE  core/setting-missing-default", out)
        self.assertIn("Agreement: 25%", out)
        self.assertEqual(call("compare", whole)[0], 2)


if __name__ == "__main__":
    unittest.main()
