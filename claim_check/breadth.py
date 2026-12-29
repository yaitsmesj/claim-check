"""How broadly a change was reviewed: five yes-or-no questions, what is missing, and who would raise the number most.

It counts who looked, from review notes. It does not say that a change is right. Nothing here asks an AI anything.
See docs/review-notes.md.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace

from claim_check.issues import _plain, read_advice
from claim_check.reviews import (BOTS, KNOWN_FAMILIES, LINE, MAKERS, TRUSTED, Found, History, Note, NoteError, Score, _cell,
                                 find_notes, format_note, maker, matches)

ACCEPT = re.compile(r"^[ \t]*Review-Accept[ \t]*:[ \t]*@?([A-Za-z0-9][A-Za-z0-9_-]*(?:\[bot\])?)[ \t\r]*$",
                    re.IGNORECASE | re.MULTILINE)
TRAILER = re.compile(r"^[ \t]*Co-authored-by[ \t]*:([^<\n]*+)<([^>\n]*+)>", re.IGNORECASE | re.MULTILINE)
STATES = {"APPROVED": "approve", "CHANGES_REQUESTED": "changes"}
# Tools that sign commits. For "" the maker of the model is not known from the name.
TOOLS = {"claude code": "anthropic", "codex": "openai", "gemini cli": "google", "qwen-coder": "alibaba", "copilot": "", "cursor": "",
         "cursor agent": "", "devin": "", "devin ai": "", "aider": "", "opencode": ""}
NEW = "someone new"
LONGEST = 200  # letters of `checked` that are kept from a review
UNKNOWN_AI = "an ai tool"


def authors_in(messages: str) -> set[str]:
    """Who the Co-authored-by lines name: makers of AI models, UNKNOWN_AI, and GitHub names of people. A person called
    Claude is a person."""
    found = set()
    for name, email in TRAILER.findall(messages):
        name, email = name.strip().lower(), email.strip().lower()
        private = re.fullmatch(r"(?:\d+\+)?([a-z0-9][a-z0-9_-]*(?:\[bot\])?)@users\.noreply\.github\.com", email)
        makers = {maker(word) for word in re.split(r"[\s\[\]()]+", name)} - {""}
        # Claude at anthropic.com is a model, and Jane at anthropic.com is a person.
        own = email.endswith("@anthropic.com") and "anthropic" in makers or email.endswith("@openai.com") and "openai" in makers
        if name in TOOLS:
            found.add(TOOLS[name] or UNKNOWN_AI)
        elif own or "[bot]" in name + email or email.startswith(("noreply@", "no-reply@")):
            found |= makers or ({"anthropic"} if email.endswith("@anthropic.com") else
                                {"openai"} if email.endswith("@openai.com") else set())
        elif private:
            found |= author(private[1])
    return found


def author(name: str) -> set[str]:
    """What --author means: a GitHub name, and also a maker when it is one or signs for one, such as claude. A person can
    be called nova, so the name itself always stays."""
    name = name.strip().lower()
    return {name, MAKERS.get(name) or (UNKNOWN_AI if TOOLS.get(name) == "" else TOOLS.get(name, name))}


def notes_from_reviews(entries: list, problems: list[str], bots=BOTS) -> list[Found]:
    """Reviews made with GitHub's own button, as `gh api repos/OWNER/REPO/pulls/N/reviews` gives them. Approving, or asking
    for changes, is a note by that person, and what they wrote is what they checked. A remark is not a review of
    everything. Each Review-Note in the text is one more note."""
    found, bots = [], {b.strip().lower() for b in bots} - {""}
    for r in _entries(entries, "reviews", problems):
        user = r.get("user") if isinstance(r.get("user"), dict) else {}
        login, body, state = str(user.get("login") or "someone"), str(r.get("body") or ""), str(r.get("state"))
        commit, source = str(r.get("commit_id") or "").lower(), f"review by {login}"
        if state in ("DISMISSED", "PENDING"):
            continue
        notes, bad = find_notes(body, source, commit)
        problems += bad
        bot = user.get("type") == "Bot"
        if bot and not notes:
            problems.append(f"{source}: the review of a bot needs a Review-Note line")
        elif not bot and state in STATES:
            text = " ".join(LINE.sub("", body).replace(";", ",").split())[:LONGEST]
            notes.append(Found(Note("human", ("all",), STATES[state], reviewer=login.lower(), commit=commit,
                                    extra=(("checked", text),) if text else ()), source, button=True))
        elif not bot and body.strip() and not notes:
            problems.append(f"{source}: a remark doesn't count as a review. Approve, ask for changes, or comment with a Review-Note")
        trusted = login.lower() in bots if bot else str(r.get("author_association")) in TRUSTED
        for f in notes:
            f.account, f.at, f.when = login, *[str(r.get("submitted_at") or "")] * 2
            if not commit:
                f.counted, f.why_not = False, "GitHub doesn't say which commit it is about"
            elif not trusted:
                f.counted, f.why_not = False, "this bot is not in --bots" if bot else "the review is not by a maintainer"
        found += notes
    return found


def _entries(data, what: str, problems: list[str]) -> list[dict]:
    if isinstance(data, list) and data and all(isinstance(page, list) for page in data):
        data = [e for page in data for e in page]  # gh api --paginate --slurp gives one list per page
    if not isinstance(data, list):
        problems.append(f"{what}: not a list from GitHub")
        return []
    return [e for e in data if isinstance(e, dict)]


def accept(comments: list, found: list[Found]) -> None:
    """A maintainer's comment `Review-Accept: ann` counts what ann wrote before it. A comment that is changed later needs a new
    one. GitHub doesn't say when the text of a review was changed, so there only ann's own approval counts, not notes in it."""
    until: dict[str, str] = {}
    for c in _entries(comments, "comments", []):
        if str(c.get("author_association")) in TRUSTED and isinstance(c.get("body"), str):
            for login in ACCEPT.findall(c["body"]):
                until[login.lower()] = max(until.get(login.lower(), ""), str(c.get("created_at") or ""))
    for f in found:
        if _acceptable(f) and f.when <= until.get(f.account.lower(), ""):
            f.counted, f.why_not = True, ""


def _acceptable(f: Found) -> bool:
    return bool(not f.counted and f.account and f.note.commit and f.when and (f.button or f.source.startswith("comment by ")))


@dataclass
class Reader:
    """One independent reviewer: a model family, or a person. Only notes about the newest version of a file count here, and
    for a person only notes from their own account."""
    who: str
    person: bool
    outside: bool           # did not write the change
    seen: set[str]          # files they read
    told: set[str]          # files they read, in notes that say what they checked
    unproven: bool          # only a commit message says so
    old: bool               # has a note about an older version
    borrowed: bool          # a person's note that somebody else wrote

    def all(self, paths: set[str]) -> bool:
        return self.told >= paths


def _readers(score: Score, found: list[Found], history: History, authors: set[str]) -> list[Reader]:
    paths = [f["path"] for f in score.files]
    names = [f["path"] for f in score.files if f["wants"]] or paths
    groups: dict[str, list[Found]] = {}
    for f in found:
        if f.counted:
            # A family we don't know can be a spelling mistake, so all of those together are one.
            who = f.note.who if f.note.family in KNOWN_FAMILIES else "other makers"
            groups.setdefault(who, []).append(f)
    texts: dict[str, str] = {}  # what was checked -> who said it first
    readers = []
    for who, notes in groups.items():
        person = notes[0].note.family == "human"
        them = {f.note.reviewer if person else f.note.family for f in notes}
        reader = Reader(who, person, not them & authors, set(), set(), all(f.source.startswith("commit ") for f in notes), False, False)
        for f in notes:
            if person and f.account is not None and f.account.lower() != f.note.reviewer:
                reader.borrowed = True
                continue
            after = history.changed_after(f.note.commit) if f.note.commit else set()
            read = {p for p in paths if f.note.saw == ("all",) or matches(p, f.note.saw)}
            reader.old |= bool(read & after)
            reader.seen |= read - after
            text = dict(f.note.extra).get("checked", "")
            if _specific(text, names) and texts.setdefault(re.sub(r"[\W_]+", "", text.lower()), who) == who:
                reader.told |= read - after
        readers.append(reader)
    return readers


def _specific(text: str, paths: list[str]) -> bool:
    """A few words, and the name of one of the files, such as cache.py, or the path of a file without an ending, such as
    bin/deploy. So "looks fine to me" is not enough."""
    long_enough = len(text.split()) >= 4 or sum(not c.isascii() for c in text) >= 6  # some languages don't use spaces
    names = {(name if "." in (name := p.rsplit("/", 1)[-1]) else p).lower() for p in paths}
    return long_enough and any(re.search(rf"(?<![a-z0-9_-]){re.escape(n)}(?![a-z0-9_-])", text.lower()) for n in names)


def _open_files(score: Score, readers: list[Reader]) -> int:
    """Files with fewer reviewers than their risk wants. Those who wrote the change count as one together."""
    count = 0
    for f in score.files:
        have = [r for r in readers if f["path"] in r.told]
        count += sum(r.outside for r in have) + any(not r.outside for r in have) < f["wants"]
    return count


def _asked(advice: dict[int, list[str]], good: list[Reader]) -> list[str]:
    """What the issues asked for in "Review by" and nobody gave yet."""
    missing = []
    for number, wanted in advice.items():
        for person, name in ((False, "another model family"), (True, "person")):
            want = [w for w in wanted if w.lower().startswith(name)]
            have = sum(r.person == person for r in good)
            missing += [f"Issue #{number} asks for a review by {w if person else name}" for w in want[have:]]
    return missing


QUESTIONS = (
    "Did anyone read every file that wants a review, as it is now?",
    "Did someone who didn't write it?",
    "Did a second one who didn't write it?",
    "Did both an AI model and a person read it?",
    "Is nothing left open?",
)


def measure(score: Score, found: list[Found], history: History | None = None, authors: set[str] = frozenset(),
            advice: dict[int, list[str]] | None = None, _again: bool = True) -> dict:
    """Five questions about the reviews of one change. `authors` holds AI families and account names that wrote it."""
    history, authors = history or History(), {a.lower() for a in authors}
    families = authors & KNOWN_FAMILIES
    by_ai = bool(families or UNKNOWN_AI in authors)
    paths = {f["path"] for f in score.files if f["wants"]} or {f["path"] for f in score.files}
    # Reading your own work is not a review. When an AI wrote it, the person who opened it is a reader, but not an outsider.
    readers = [r for r in _readers(score, found, history, authors) if paths and (r.outside or by_ai)]
    read = any(r.seen >= paths for r in readers)
    good = [r for r in readers if r.told >= paths]
    outside = [r for r in good if r.outside]
    asked, open_files = _asked(advice or {}, outside), _open_files(score, readers)
    changes = any(" asked for changes " in g for g in score.gaps)
    answers = [read, len(outside) >= 1, len(outside) >= 2, any(r.person for r in good) and any(not r.person for r in good),
               bool(good) and not (open_files or changes or asked)]
    short = "1 file has fewer reviewers than its" if open_files == 1 else f"{open_files} files have fewer reviewers than their"
    left = [*([f"{short} risk wants, counting those who say what they checked"] if open_files else []),
            *(["someone asked for changes"] if changes else []), *asked]
    result = {"points": sum(answers), "of": len(QUESTIONS),
              "questions": [{"question": q, "yes": a} for q, a in zip(QUESTIONS, answers)], "left_open": left,
              "written_by": sorted(authors), "ai_known": bool(families),
              "only_in_commits": sorted(r.who for r in readers if r.told and r.unproven), "hints": [], "next": [], "gain": 0, "also": []}
    if not _again or not paths:
        return result
    for r in readers:
        if r.borrowed and not r.seen:
            result["hints"].append(f"The note for {r.who} is not from their own account.")
        elif not r.seen >= paths:
            result["hints"].append(f"{r.who} read {'an older version' if r.old else 'only a part'}.")
        elif not r.told >= paths:
            result["hints"].append(f"{r.who} doesn't say in their own words what they checked: what they tried, with the name of a "
                                   f"file that wants a review, such as {min(paths)}. It goes after checked= in a note, or in the "
                                   "text of a review.")
    late = [f for f in found if not f.counted and f.account and "maintainer" in f.why_not and
            (not f.note.commit or history.resolve(f.note.commit))]
    waiting = sorted({f.account for f in late if _acceptable(f)})
    result["hints"] += [f"The review by {w} waits for a maintainer, who can count it with the comment: Review-Accept: {w}"
                        for w in waiting]
    result["hints"] += [f"{w} wrote a note that can't be counted yet. It has to be a comment, with commit= in it." for w in
                        sorted({f.account for f in late if not _acceptable(f)} - set(waiting))]
    # Who would raise the number most? Try each kind of reviewer and measure again.
    path = min(paths)

    def gain(family: str, name: str = "") -> int:
        extra = Found(Note(family, ("all",), "approve", reviewer=name, extra=(("checked", f"tried the new code in {path}"),)), "file")
        return measure(score, [*found, extra], history, authors, advice, False)["points"] - result["points"]

    here = sorted(families | {r.who for r in readers if not r.person and r.told >= paths} - {"other makers"})
    other = next((f for f in sorted(KNOWN_FAMILIES - {"human"}) if f not in {r.who for r in readers} | authors), "human")
    gains = [(gain(other, NEW), f"an AI model that is not made by {' or '.join(here)}" if here else "an AI model"),
             (gain("human", NEW), "a person who didn't write it")]
    best = max(g for g, _ in gains)
    if best > 0:
        result["gain"], result["next"] = best, [label for g, label in gains if g == best]
    if by_ai:
        # An AI wrote it, so the person who opened it can read it too. That is not an outside review.
        result["also"] = [{"who": login, "gain": more} for login in sorted(authors - KNOWN_FAMILIES - {UNKNOWN_AI})
                          if author(login) == {login} and (more := gain("human", login)) > 0]
    return result


def issue_advice(issues: list) -> dict[int, list[str]]:
    """What each issue asks for under "Review by". It can only add to what a change wants."""
    wanted = {}
    for i in issues:
        if not isinstance(i, dict) or not isinstance(i.get("number"), int):
            raise NoteError("--issue: not an issue, as gh api repos/OWNER/REPO/issues/N gives it")
        a = read_advice(i.get("body"))
        if a:
            wanted[i["number"]] = [who[:LONGEST] for who in a.review[:4]]
    return wanted


def keep_lines(score: Score, found: list[Found], history: History) -> list[str]:
    """Notes about the newest version, ready for the message of a squash merge: comments are lost when it is merged."""
    def clean(text: str, longest: int = LONGEST) -> str:
        # In a commit message, #7 or GH-7 or an address can close an issue, @ann calls her, and [skip ci] stops the tests.
        return " ".join(re.sub(r"(?i)[#@\[\]`<>]|://|\bgh-(?=\d)", " ", text)[:longest].split())

    lines = []
    for f in sorted(found, key=lambda f: (history.position(f.note.commit) if f.counted and f.note.commit else float("inf"), f.at)):
        # Only a note that counts has a commit that git knows.
        if f.counted and not f.source.startswith("commit ") and not (f.note.commit and history.changed_after(f.note.commit)):
            extra = tuple((k, clean(v) or "-") for k, v in f.note.extra)
            if any(clean(p) != p for p in f.note.saw) or clean(f.note.reviewer, 60) != f.note.reviewer:
                continue
            try:
                line = format_note(replace(f.note, commit="", model=clean(f.note.model, 60), extra=extra))
            except NoteError:
                continue  # it can't be written again in the same way
            lines += [line] if line not in lines else []
    return lines


def headline(b: dict) -> str:
    return f"Review breadth: {b['points']} of {b['of']}"


def _lines(b: dict, cell) -> list[str]:
    lines = [f"- {'✅' if q['yes'] else '⬜'} {q['question']}" + (f" No: {cell('; '.join(b['left_open']))}." if n == 4 and b["left_open"] else "")
             for n, q in enumerate(b["questions"])]
    if b["next"]:
        lines += ["", f"**Raises it most now (+{b['gain']}):** a review of the whole change by {cell(', or by '.join(b['next']))}."]
    if b["also"]:
        them = ", or ".join(f"{a['who']} reads it too (+{a['gain']})" for a in b["also"])
        lines.append(f"An AI wrote this, so it also helps when {cell(them)}.")
    lines += [""] + [f"- {cell(h)}" for h in b["hints"]] if b["hints"] else []
    if not b["ai_known"]:
        lines += ["", "We can't tell which maker's AI wrote this, if any did. So a review by that maker looks like one from outside."]
    if b["only_in_commits"]:
        lines += ["", f"Only a commit message says that {cell(', '.join(b['only_in_commits']))} reviewed this."]
    return lines


def as_text(b: dict) -> str:
    return "\n".join(_plain(line) for line in [headline(b), *(x.replace("**", "") for x in _lines(b, str)), "", WHAT]) + "\n\n"


WHAT = "Breadth counts who looked. It doesn't mean that the change is right: many reviewers can miss the same bug."


def as_markdown(b: dict, commit: str = "", keep: list[str] = ()) -> str:
    lines = [f"### {headline(b)} {'●' * b['points']}{'○' * (b['of'] - b['points'])}", "", *_lines(b, _cell), "", WHAT, "",
             "<details><summary><b>Add a review</b>: any AI model, or you</summary>", "",
             "**A person:** read the change, press *Review changes* on GitHub, and approve or ask for changes. Write what you tried, and name a changed file.", "",
             "**An AI model:** read the change without help from whoever wrote it. Then comment here with one line of its own, and only",
             "for a review that really happened:", "", "```",
             f"Review-Note: family=YOUR-MAKER; model=YOUR-MODEL; saw=all; verdict=comment; commit={commit[:12] or 'COMMIT'}; checked=WHAT YOU TRIED, WITH A FILE NAME",
             "```", "", "`verdict` is `approve`, `changes` or `comment`. Report bugs in words too.",
             "For example: `checked=ran cache.py with an empty key, and read the locking twice`.", "",
             *([f"**You, {b['also'][0]['who']}:** GitHub doesn't let you approve your own pull request, so comment with this line after you",
                "read it:", "", "```", f"Review-Note: family=human; reviewer={b['also'][0]['who']}; saw=all; verdict=comment; "
                f"commit={commit[:12] or 'COMMIT'}; checked=WHAT YOU TRIED, WITH A FILE NAME", "```", ""] if b["also"] else []),
             "**Not a maintainer?** A maintainer reads your review and counts it with the comment `Review-Accept: YOUR-NAME`.", "",
             "A review by button changes the score in a minute or two. A comment counts from the next run of this check.", "", "</details>", ""]
    if keep:
        lines += ["<details><summary>Before you merge: keep these reviews</summary>", "",
                  "Comments don't reach `main`. Put these lines at the end of the merge message:", "", "```", *keep, "```", "", "</details>", ""]
    return "\n".join(lines) + "\n"
