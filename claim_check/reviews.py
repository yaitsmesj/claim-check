"""Review notes: which model families looked at a change, what each one saw, and where reviews are missing.

The format is in docs/review-notes.md. Nothing here asks an AI anything: notes are read, counted and compared with the
files that changed. A note is a claim by whoever wrote it, and the report says where each one came from.
"""
from __future__ import annotations

import json
import re
import subprocess
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path

KEY = "Review-Note"
VERDICTS = ("approve", "changes", "comment")
FIELDS = ("family", "model", "reviewer", "saw", "verdict", "commit")
LINE = re.compile(rf"^[ \t]*{KEY}[ \t]*:(.*)$", re.IGNORECASE | re.MULTILINE)
NAME = re.compile(r"[a-z0-9][a-z0-9._-]*")
FIELD_NAME = re.compile(r"[a-z][a-z0-9-]*")
COMMIT = re.compile(r"[0-9a-f]{7,64}")
# Who makes a model, from the start of its name. Families count, not versions.
MAKERS = {
    "claude": "anthropic", "gpt": "openai", "o1": "openai", "o3": "openai", "o4": "openai", "codex": "openai",
    "gemini": "google", "gemma": "google", "llama": "meta", "mistral": "mistral", "mixtral": "mistral",
    "codestral": "mistral", "devstral": "mistral", "qwen": "alibaba", "deepseek": "deepseek", "grok": "xai",
    "command": "cohere", "kimi": "moonshot", "glm": "zhipu", "nova": "amazon", "phi": "microsoft",
}
KNOWN_FAMILIES = set(MAKERS.values()) | {"human"}
TRUSTED = {"OWNER", "MEMBER", "COLLABORATOR"}
BOTS = ("github-actions[bot]",)
MARKER = "<!-- claim-check reviews -->"


class NoteError(ValueError):
    """A review note that can't be read as written."""


@dataclass(frozen=True)
class Note:
    family: str
    saw: tuple[str, ...]
    verdict: str
    model: str = ""
    reviewer: str = ""
    commit: str = ""
    extra: tuple[tuple[str, str], ...] = ()

    @property
    def who(self) -> str:
        """The reviewer that independence counts: a family, or one person."""
        return f"{self.reviewer} (person)" if self.family == "human" else self.family


def maker(model: str) -> str:
    """The family of a model whose name we know, or ''. Looks at each part of names like us.anthropic.claude-x."""
    for part in re.split(r"[./]", model.lower()):
        for start in sorted(MAKERS, key=len, reverse=True):
            if part.startswith(start) and not part[len(start):len(start) + 1].isalpha():
                return MAKERS[start]
    return ""


def parse_note(text: str) -> Note:
    """Read one note, with or without 'Review-Note:' in front."""
    if not isinstance(text, str):
        raise NoteError("a note is text")
    found = LINE.fullmatch(text.strip())
    body = (found.group(1) if found else text).strip()
    if "\n" in body or "\r" in body:
        raise NoteError("a note is one line")
    values: dict[str, str] = {}
    for part in body.split(";"):
        if not part.strip():
            continue
        key, eq, value = part.partition("=")
        key, value = key.strip().lower(), value.strip()
        if not eq or not FIELD_NAME.fullmatch(key):
            raise NoteError(f"not a field=value pair: {part.strip()!r}")
        if key in values:
            raise NoteError(f"{key} is given twice")
        if not value:
            raise NoteError(f"{key} has no value")
        values[key] = value
    model, reviewer = values.pop("model", ""), values.pop("reviewer", "").lower()
    family = values.pop("family", "").lower() or maker(model)
    family = maker(family) or family  # family=claude means anthropic
    if not family:
        raise NoteError("family is missing, and the model doesn't say which family it is")
    if not NAME.fullmatch(family):
        raise NoteError(f"family must be a short name in small letters, such as anthropic: {family!r}")
    if family == "human" and not reviewer:
        raise NoteError("a note by a person needs reviewer=, so two people count as two")
    if model and maker(model) and maker(model) != family:
        raise NoteError(f"{model} is made by {maker(model)}, not {family}")
    if "saw" not in values:
        raise NoteError("saw is missing: say all, or list the files")
    saw = tuple(p.strip().removeprefix("./") for p in values.pop("saw").split(","))
    if not all(saw) or ("all" in saw and len(saw) > 1):
        raise NoteError("saw is all, or a list of files with commas between them")
    verdict = values.pop("verdict", "").lower()
    if verdict not in VERDICTS:
        raise NoteError(f"verdict must be one of {', '.join(VERDICTS)}")
    commit = values.pop("commit", "").lower()
    if commit and not COMMIT.fullmatch(commit):
        raise NoteError(f"commit must be a commit id of 7 to 64 letters 0-9 and a-f: {commit!r}")
    return Note(family, saw, verdict, model, reviewer, commit, tuple(sorted(values.items())))


def format_note(note: Note) -> str:
    """The one line for a commit message or a comment. parse_note gives the same note back."""
    if any("," in p for p in note.saw):
        raise NoteError("a file in saw can't have a comma in its name")
    pairs = [("family", note.family), ("model", note.model), ("reviewer", note.reviewer), ("saw", ",".join(note.saw)),
             ("verdict", note.verdict), ("commit", note.commit), *note.extra]
    line = f"{KEY}: " + "; ".join(f"{k}={v}" for k, v in pairs if v)
    if parse_note(line) != note:
        raise NoteError(f"this can't be written as a note without changing it: {note}")
    return line


@dataclass
class Found:
    """A note with where it came from, and whether it counts."""
    note: Note
    source: str
    counted: bool = True
    why_not: str = ""
    account: str | None = None  # who posted it on GitHub; "" for a commit message, None when we were given a file
    at: str = ""  # when it was posted there
    when: str = ""  # when it was last changed there
    button: bool = False  # made by GitHub's own review button, not written as a note


def find_notes(text: str, source: str, commit: str = "") -> tuple[list[Found], list[str]]:
    """Every note in a text, such as a commit message. Notes that can't be read are problems, not errors."""
    found, problems = [], []
    for match in LINE.finditer(text):
        try:
            note = parse_note(match.group(1))
        except NoteError as e:
            problems.append(f"{source}: {e}")
            continue
        if commit and not note.commit:
            note = replace(note, commit=commit)
        found.append(Found(note, source))
    return found, problems


def notes_from_comments(comments: list, problems: list[str], bots=BOTS) -> list[Found]:
    """Notes in GitHub comments, as `gh api repos/OWNER/REPO/issues/N/comments` gives them. Only bots in `bots` count,
    because many bots answer strangers, and can be asked to repeat a note."""
    found, bots = [], {b.strip().lower() for b in bots} - {""}
    if isinstance(comments, list) and comments and all(isinstance(page, list) for page in comments):
        comments = [c for page in comments for c in page]  # gh api --paginate --slurp gives one list per page
    if not isinstance(comments, list):
        problems.append("comments: not a list of GitHub comments")
        return found
    for c in comments:
        if not isinstance(c, dict) or not isinstance(c.get("body"), str):
            problems.append("comments: an entry is not a GitHub comment")
            continue
        user = c.get("user") if isinstance(c.get("user"), dict) else {}
        login = str(user.get("login") or "someone")
        if MARKER in c["body"]:
            continue  # our own report, which lists notes but is not one
        notes, bad = find_notes(c["body"], f"comment by {login}")
        problems += bad
        bot = user.get("type") == "Bot"
        trusted = login.lower() in bots if bot else c.get("author_association") in TRUSTED
        for f in notes:
            f.account, f.at, f.when = login, str(c.get("created_at") or ""), str(c.get("updated_at") or c.get("created_at") or "")
            if not trusted:
                f.counted, f.why_not = False, ("this bot is not in --bots" if bot else "the comment is not by a maintainer")
            elif not f.note.commit:
                f.counted, f.why_not = False, "a note in a comment must say commit="
        found += notes
    return found


@dataclass
class Rule:
    level: str
    families: int
    paths: tuple[str, ...] = ()
    words: tuple[str, ...] = ()

    def fits(self, path: str) -> bool:
        return matches(path, self.paths) or bool(self.words and set(self.words) & words_of(path))


def words_of(path: str) -> set[str]:
    """The words in a path: src/authService/sign_in.py has src, auth, service, sign, in and py."""
    path = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", path)
    path = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", path)  # JWTToken: JWT, Token
    path = re.sub(r"([A-Za-z])([0-9])|([0-9])([A-Za-z])", r"\1\3 \2\4", path)  # oauth2: oauth, 2
    return set(re.split(r"[^a-z0-9]+", path.lower())) - {""}


DEFAULT_RULES = (
    Rule("high", 2, (".github/**", "**/action.yml", "**/action.yaml", "**/Dockerfile", "**/requirements*.txt",
                     "**/*.lock", "**/package-lock.json", "**/pnpm-lock.yaml", "**/go.sum", "**/migrations/**")),
    Rule("low", 0, ("docs/**", "**/*.md", "**/LICENSE", "**/NOTICE")),
    Rule("high", 2, (), ("auth", "oauth", "login", "logout", "signin", "signup", "sign", "token", "tokens", "jwt", "session", "sessions", "password", "passwords",
          "secret", "secrets", "credential", "credentials", "crypto", "encrypt", "decrypt", "payment", "payments",
          "billing", "checkout", "refund", "refunds", "permission", "permissions", "acl", "sudo", "admin")),
)
DEFAULT_LEVEL = Rule("normal", 1)


def load_rules(path: Path | None) -> tuple[tuple[Rule, ...], Rule]:
    """Risk rules from a TOML file, or the defaults. The first rule whose paths match a file decides."""
    if path is None:
        return DEFAULT_RULES, DEFAULT_LEVEL
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise NoteError(f"{path}: {e}") from None
    unknown = set(data) - {"risk", "otherwise"}
    if unknown:
        raise NoteError(f"{path}: unknown parts {', '.join(sorted(unknown))}")

    def rule(d, where: str, need_paths: bool) -> Rule:
        if not isinstance(d, dict) or set(d) - {"level", "families", "paths", "words"}:
            raise NoteError(f"{path}: {where} has level, families, paths and words, nothing else")
        level, families = d.get("level", "normal"), d.get("families", 1)
        paths, words = d.get("paths", []), d.get("words", [])
        if not isinstance(level, str) or not NAME.fullmatch(level):
            raise NoteError(f"{path}: {where} level must be a short name")
        if not isinstance(families, int) or isinstance(families, bool) or not 0 <= families <= 20:
            raise NoteError(f"{path}: {where} families must be a whole number from 0 to 20")
        for name, items in (("paths", paths), ("words", words)):
            if not isinstance(items, list) or not all(isinstance(p, str) and p for p in items):
                raise NoteError(f"{path}: {where} {name} must be a list of texts")
        if need_paths and not paths and not words:
            raise NoteError(f"{path}: {where} needs paths or words")
        return Rule(level, families, tuple(paths), tuple(w.lower() for w in words))

    risks = data.get("risk", [])
    if not isinstance(risks, list):
        raise NoteError(f"{path}: write each rule as [[risk]]")
    return tuple(rule(d, f"risk {n + 1}", True) for n, d in enumerate(risks)), rule(data.get("otherwise", {}), "otherwise", False)


def glob(pattern: str) -> re.Pattern:
    """`*` stays inside one folder, `**/` is any number of folders, `?` is one letter. A trailing / means everything inside."""
    if pattern.endswith("/"):
        pattern += "**"
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out, re.IGNORECASE)


def matches(path: str, patterns: tuple[str, ...]) -> bool:
    return any(glob(p).fullmatch(path) for p in patterns)


@dataclass
class Change:
    path: str
    lines: int = 1


@dataclass
class Score:
    files: list[dict] = field(default_factory=list)
    reviewers: list[str] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)
    notes: list[dict] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        total = len(self.files)
        lines = sum(f["lines"] for f in self.files)
        seen = [f for f in self.files if f["seen_by"]]
        return {
            "reviewers": self.reviewers,
            "independence": len(self.reviewers),
            "coverage": {"files": len(seen), "of_files": total, "lines": sum(f["lines"] for f in seen), "of_lines": lines},
            "gaps": self.gaps,
            "files": self.files,
            "notes": self.notes,
            "problems": self.problems,
        }


class History:
    """What git knows about a change. A plain History knows nothing: every note is about the last commit."""

    def resolve(self, commit: str) -> list[str]:
        return [commit]

    def position(self, commit: str) -> int:
        return 0

    def changed_after(self, commit: str) -> set[str]:
        return set()


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def score(changes: list[Change], found: list[Found], rules: tuple[tuple[Rule, ...], Rule] | None = None,
          history: History | None = None, problems: list[str] | None = None) -> Score:
    """Compare notes with the changed files."""
    risks, otherwise = rules or (DEFAULT_RULES, DEFAULT_LEVEL)
    history = history or History()
    s = Score(problems=list(problems or []))
    rewritten = []  # requests for changes about a commit that is gone, after a rebase or a forced push
    for f in found:
        if f.counted and f.note.commit:
            hits = history.resolve(f.note.commit)
            if len(hits) != 1:
                f.counted = False
                if not hits and f.note.verdict == "changes":
                    rewritten.append(f)
                f.why_not = (f"commit {f.note.commit} is not part of this change" if not hits else
                             f"commit {f.note.commit} is too short: more than one commit starts with it")
            else:
                f.note = replace(f.note, commit=hits[0])
    for family in sorted({f.note.family for f in found if f.counted} - KNOWN_FAMILIES):
        s.problems.append(f"family {family} is not one we know. It still counts; check the spelling.")
    # Oldest first, so the last note of a reviewer is the newest. A note without a commit is about the last commit.
    counted = sorted((f for f in found if f.counted),
                     key=lambda f: (history.position(f.note.commit) if f.note.commit else float("inf"), f.at))
    s.reviewers = sorted({f.note.who for f in counted})
    last: dict[str, Found] = {}
    for f in counted:
        if f.note.verdict != "comment" or f.note.who not in last:  # a remark doesn't take back a request for changes
            last[f.note.who] = f
    for who, f in last.items():
        if f.note.verdict == "changes":
            s.gaps.append(f"{who} asked for changes ({f.source}) and has not approved since.")
    # An approval from before the request doesn't answer it.
    for f in {f.note.who: f for f in rewritten if not any(a.note.who == f.note.who and a.note.verdict == "approve" and
                                                         not (a.at and a.at < f.at) for a in counted)}.values():
        s.gaps.append(f"{f.note.who} asked for changes ({f.source}, on an older version) and has not approved since.")
    stale_gaps, wanted = [], 0
    for c in sorted(changes, key=lambda c: c.path):
        rule = next((r for r in risks if r.fits(c.path)), otherwise)
        wanted = max(wanted, rule.families)
        seen, stale = set(), set()
        for f in counted:
            if not (f.note.saw == ("all",) or matches(c.path, f.note.saw)):
                continue
            after = history.changed_after(f.note.commit) if f.note.commit else set()
            (stale if c.path in after else seen).add(f.note.who)
        stale -= seen
        s.files.append({"path": c.path, "lines": c.lines, "level": rule.level, "wants": rule.families,
                        "seen_by": sorted(seen), "older_review_by": sorted(stale), "gap": len(seen) < rule.families})
        if len(seen) < rule.families:
            got = f"seen by {len(seen)}: {', '.join(sorted(seen))}" if seen else "seen by nobody"
            s.gaps.append(f"{c.path} is {rule.level} risk and wants {plural(rule.families, 'reviewer', 'independent reviewers')}; {got}.")
        if stale and len(seen) < rule.families:  # only where it leaves the file short of reviewers
            stale_gaps.append(f"{c.path} changed after the review by {', '.join(sorted(stale))}.")
    s.gaps += stale_gaps
    if not counted and wanted:
        s.gaps.insert(0, "No review notes." if not found else "No review notes that count.")
    s.notes = [{"who": f.note.who, "family": f.note.family, "model": f.note.model, "saw": list(f.note.saw),
                "verdict": f.note.verdict, "checked": dict(f.note.extra).get("checked", ""), "commit": f.note.commit, "source": f.source, "counted": f.counted,
                "why_not": f.why_not} for f in found]
    return s


def headline(d: dict) -> str:
    n, cov = d["independence"], d["coverage"]
    who = plural(n, "reviewer", "independent reviewers") if n else "no reviewers"
    seen = f"{cov['files']} of {plural(cov['of_files'], 'changed file', 'changed files')} seen"
    gaps = plural(len(d["gaps"]), "gap", "gaps") if d["gaps"] else "no gaps"
    return f"{who}, {seen}, {gaps}"


def as_text(d: dict) -> str:
    lines = [headline(d)]
    if d["reviewers"]:
        lines.append("Reviewers: " + ", ".join(d["reviewers"]))
    if d["gaps"]:
        lines += ["", "Gaps:", *(f"- {g}" for g in d["gaps"])]
    if d["files"]:
        lines += ["", "Files:"]
        for f in d["files"]:
            lines.append(f"  {'GAP ' if f['gap'] else 'ok  '} {f['path']} ({f['level']}, wants {f['wants']}): "
                         f"{', '.join(f['seen_by']) or 'nobody'}")
    if d["notes"]:
        lines += ["", "Notes:"]
        for n in d["notes"]:
            why = "" if n["counted"] else f"  NOT COUNTED: {n['why_not']}"
            lines.append(f"  {n['who']} {n['model']} said {n['verdict']}, saw {','.join(n['saw'])}; {n['source']}{why}")
    if d["problems"]:
        lines += ["", "Problems:", *(f"- {p}" for p in d["problems"])]
    lines += ["", "A note is a claim by whoever wrote it. Nothing here checks that the review happened."]
    return "\n".join(lines) + "\n"


def _cell(text) -> str:
    """Paths and notes come from whoever wrote them: no HTML, links, pictures, @-mentions or broken tables."""
    text = re.sub(r"[\x00-\x1f]", " ", str(text)).replace("&", "&amp;").replace("<", "&lt;")
    text = re.sub(r"([\\`*_{}\[\]()#!|~>])", r"\\\1", text).replace("@", "@&#8203;")
    return re.sub(r"(?i)(://|www\.)", lambda m: m.group(1)[0] + "&#8203;" + m.group(1)[1:], text)


def as_markdown(d: dict) -> str:
    cell = _cell
    lines = [MARKER, f"**Reviews: {headline(d)}**", ""]
    if d["gaps"]:
        lines += [*(f"- {cell(g)}" for g in d["gaps"]), ""]
    if d["files"]:
        lines += ["| File | Risk | Wants | Seen by |", "|---|---|---|---|"]
        for f in d["files"]:
            mark = "**gap** " if f["gap"] else ""
            lines.append(f"| {mark}{cell(f['path'])} | {f['level']} | {f['wants']} | {cell(', '.join(f['seen_by']) or 'nobody')} |")
        lines.append("")
    if d["notes"]:
        lines += ["<details><summary>Review notes</summary>", "", "| Who | Model | Said | Saw | Checked | From | Counted |",
                  "|---|---|---|---|---|---|---|"]
        for n in d["notes"]:
            counted = "yes" if n["counted"] else f"no: {cell(n['why_not'])}"
            lines.append(f"| {cell(n['who'])} | {cell(n['model'])} | {n['verdict']} | {cell(','.join(n['saw']))} | {cell(n['checked'][:200])} | "
                         f"{cell(n['source'])} | {counted} |")
        lines += ["", "</details>", ""]
    if d["problems"]:
        lines += ["Problems:", *(f"- {cell(p)}" for p in d["problems"]), ""]
    lines.append("_A note is a claim by whoever wrote it. [How review notes work](https://github.com/yaitsmesj/claim-check/blob/main/docs/review-notes.md)_")
    return "\n".join(lines) + "\n"


def as_badge(d: dict) -> str:
    """A shields.io endpoint badge."""
    if not d["independence"]:
        message, color = "no counted notes" if d["notes"] else "no notes", "lightgrey"
    else:
        cov = d["coverage"]
        pct = round(100 * cov["files"] / cov["of_files"]) if cov["of_files"] else 100
        message = f"{plural(d['independence'], 'reviewer', 'reviewers')}, {pct}% seen"
        color = "brightgreen" if not d["gaps"] else "yellow"
    return json.dumps({"schemaVersion": 1, "label": "AI reviews", "message": message, "color": color}) + "\n"


# Settings of the computer, or a .gitmodules in the change itself, must not hide a changed file.
DIFF = ["--no-ext-diff", "--no-textconv", "--no-relative", "--ignore-submodules=none"]


def _git(args: list[str], cwd: Path | None) -> str:
    args = [args[0], *(DIFF if args[0] == "diff" else []), *args[1:]]
    try:
        done = subprocess.run(["git", "-c", "log.showSignature=false", *args], cwd=cwd, capture_output=True, check=False)
    except OSError as e:
        raise NoteError(f"git could not run: {e}") from None
    if done.returncode:
        said = done.stderr.decode("utf-8", "replace").strip().splitlines() or ["no reason given"]
        # Git can print its whole manual after the reason.
        reason = next((line for line in said if line.startswith("fatal:")), said[0])
        raise NoteError(f"git {args[0]}: {reason}")
    return done.stdout.decode("utf-8", "replace")


def _check_refs(base: str, head: str, cwd: Path | None) -> None:
    _git(["rev-parse", "--git-dir"], cwd)
    for option, ref in (("--base", base), ("--head", head)):
        if ref.startswith("-"):
            raise NoteError(f"not a git ref: {ref!r}")
        try:
            _git(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], cwd)
        except NoteError:
            raise NoteError(f"git doesn't know {ref!r} here: choose another with {option}") from None


class GitHistory(History):
    def __init__(self, base: str, head: str, cwd: Path | None, changed: set[str]):
        self.head, self.cwd, self.changed = head, cwd, changed
        self.order = _git(["rev-list", "--reverse", f"{base}..{head}", "--"], cwd).split()
        self.cache: dict[str, set[str]] = {}

    def resolve(self, commit: str) -> list[str]:
        return [c for c in self.order if c.startswith(commit)]

    def position(self, commit: str) -> int:
        return self.order.index(commit)

    def changed_after(self, commit: str) -> set[str]:
        if commit not in self.cache:
            names = _git(["diff", "--name-only", "--no-renames", "-z", commit, self.head, "--"], self.cwd)
            self.cache[commit] = set(filter(None, names.split("\0"))) & self.changed
        return self.cache[commit]


def from_git(base: str, head: str = "HEAD", cwd: Path | None = None,
             trailers: bool = True) -> tuple[list[Change], list[Found], list[str], GitHistory]:
    """The files changed from base to head, the notes in the commit messages, and what git knows about the commits.
    With trailers=False, notes in commit messages are listed but not counted: use it when strangers wrote the commits."""
    _check_refs(base, head, cwd)
    out = _git(["diff", "--numstat", "--no-renames", "-z", f"{base}...{head}", "--"], cwd)
    changes = []
    for entry in filter(None, out.split("\0")):
        added, removed, path = entry.split("\t", 2)
        lines = int(added) + int(removed) if added.isdigit() and removed.isdigit() else 1
        changes.append(Change(path, max(lines, 1)))
    found, problems = [], []
    log = _git(["log", "--reverse", "--format=%H%x00%B%x1e", f"{base}..{head}", "--"], cwd)
    for record in filter(str.strip, log.split("\x1e")):
        sha, _, message = record.strip("\n").partition("\0")
        notes, bad = find_notes(message, f"commit {sha[:10]}", sha.lower())
        for f in notes:
            f.account = ""
        if not trailers:
            for f in notes:
                f.counted, f.why_not = False, "notes in the commits of this change are not counted here"
        found += notes
        problems += bad
    return changes, found, problems, GitHistory(base, head, cwd, {c.path for c in changes})


def messages(base: str, head: str = "HEAD", cwd: Path | None = None) -> str:
    """The messages of the commits from base to head without merges, with the author of each as one more Co-authored-by line."""
    return _git(["log", "--no-merges", "--format=%B%nCo-authored-by: %an <%ae>", f"{base}..{head}", "--"], cwd)


def commit_id(ref: str, cwd: Path | None = None) -> str:
    return _git(["rev-parse", ref], cwd).strip()


def each(base: str, head: str = "HEAD", cwd: Path | None = None, rules=None, last: int = 0) -> dict:
    """Score each commit from base to head on its own, following the first parent. On a main branch where every pull
    request is squashed into one commit, this is one row per pull request. last=N keeps only the newest N."""
    _check_refs(base, head, cwd)
    log = _git(["log", "--first-parent", "--format=%H%x00%P%x00%s", f"{base}..{head}", "--"], cwd)
    rows = []
    for line in [l for l in log.split("\n") if l][: last or None]:
        sha, parents, subject = line.split("\0", 2)
        if not parents:
            continue
        changes, found, problems, history = from_git(parents.split()[0], sha, cwd)
        d = score(changes, found, rules, history, problems).to_dict()
        rows.append({"commit": sha, "subject": subject, "reviewers": d["reviewers"], "gaps": d["gaps"],
                     "files": d["coverage"]["of_files"]})
    return {"changes": rows, "with_notes": sum(1 for r in rows if r["reviewers"]),
            "two_or_more": sum(1 for r in rows if len(r["reviewers"]) >= 2),
            "without_gaps": sum(1 for r in rows if not r["gaps"])}


def each_headline(d: dict) -> str:
    n = len(d["changes"])
    return (f"{plural(n, 'change', 'changes')}: {d['with_notes']} with review notes, {d['two_or_more']} reviewed by 2 "
            f"or more, {d['without_gaps']} without gaps")


def each_as_text(d: dict) -> str:
    lines = [each_headline(d), ""]
    for r in d["changes"]:
        lines.append(f"  {r['commit'][:10]} {'ok ' if not r['gaps'] else 'GAP'} {', '.join(r['reviewers']) or 'no notes'}: "
                     f"{r['subject']}")
    return "\n".join(lines) + "\n"


def each_as_markdown(d: dict) -> str:
    cell = _cell
    lines = [f"**{each_headline(d)}**", "", "| Commit | Reviewers | Gaps | Change |", "|---|---|---|---|"]
    for r in d["changes"]:
        lines.append(f"| {r['commit'][:10]} | {cell(', '.join(r['reviewers']) or 'none')} | {len(r['gaps'])} | "
                     f"{cell(r['subject'])} |")
    return "\n".join(lines) + "\n"


def each_as_badge(d: dict) -> str:
    n = len(d["changes"])
    if not d["with_notes"]:
        message, color = "no notes yet", "lightgrey"
    else:
        message = f"{d['two_or_more']} of {plural(n, 'change', 'changes')} by 2+"
        color = "brightgreen" if d["two_or_more"] == n else "yellow" if d["two_or_more"] else "orange"
    return json.dumps({"schemaVersion": 1, "label": "AI reviews", "message": message, "color": color}) + "\n"
