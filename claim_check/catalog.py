"""Loads packs of intents and enforces the rules an intent must meet to be in one.

A pack is a folder with a pack.toml, a terms.toml and one folder for each intent. Packs come from
three places: this package, installed packages that announce one, and folders named by the user.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import re
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

BUILT_IN = Path(__file__).parent / "packs"
ENTRY_POINT = "claim_check.packs"
ARG_KINDS = {"target", "inputs", "list", "text", "table", "choice", "any"}
SABOTAGE = {"junk", "raise", "echo", "counter", "open", "changes"}
STATUSES = ("tested", "reviewed", "field-tested")

# Words that hide a decision. They may not appear in a sentence or a definition.
VAGUE = set("""appropriate appropriately properly proper correct correctly right rightly valid invalid good bad nice
works working work respected respects respect honoured handles handled handle gracefully robust robustly safe safely
secure securely fast slow quickly reasonable reasonably sensible expected normal normally usual usually suitable
relevant necessary as-needed etc clean clear clearly user-friendly intuitive efficient efficiently reliable reliably
should might may""".split())


class CatalogError(Exception):
    """An intent in the library breaks a rule."""


@dataclass
class Intent:
    id: str
    folder: Path
    version: int
    sentence: str
    why: str
    args: dict
    not_checked: list[str]
    suggest_when: list[str]
    status: str
    reviewers: list[str]
    sabotage: dict = field(default_factory=dict)
    includes: list[str] = field(default_factory=list)
    whole: str = ""

    @property
    def required(self) -> set[str]:
        return {k for k, v in self.args.items() if "default" not in v}


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@dataclass
class Pack:
    name: str
    folder: Path
    version: int
    description: str
    tasks: list[str]
    maintainers: list[str]
    no_check: list[str]
    left_to_you: list[str]
    terms: dict[str, str]
    intents: dict[str, Intent]

    @property
    def fingerprint(self) -> str:
        """Changes when any file in the pack changes, so a report says exactly what was used."""
        h = hashlib.sha256()
        for path in sorted(p for p in self.folder.rglob("*") if p.suffix in (".py", ".toml")):
            h.update(path.relative_to(self.folder).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
        return h.hexdigest()[:12]


class Catalog(dict):
    """All intents by id, plus the packs they came from."""

    def __init__(self, packs: list[Pack]):
        super().__init__({i.id: i for p in packs for i in p.intents.values()})
        self.packs = {p.name: p for p in packs}

    def pack_of(self, intent_id: str) -> Pack:
        return self.packs[intent_id.split("/")[0]]

    def terms_for(self, intent_id: str) -> dict[str, str]:
        return {**self.packs["core"].terms, **self.pack_of(intent_id).terms}


def load_intent(folder: Path) -> Intent:
    try:
        data = tomllib.loads((folder / "intent.toml").read_text("utf-8"))
        known = set(Intent.__dataclass_fields__) - {"folder"}
        extra = set(data) - known
        if extra:
            raise CatalogError(f"{folder}: unknown keys {sorted(extra)}")
        return Intent(folder=folder, **data)
    except (OSError, tomllib.TOMLDecodeError, TypeError) as e:
        raise CatalogError(f"{folder}: {e}") from e


def load_pack(folder: Path) -> Pack:
    folder = Path(folder).resolve()
    try:
        data = tomllib.loads((folder / "pack.toml").read_text("utf-8"))
        terms_file = folder / "terms.toml"
        terms = tomllib.loads(terms_file.read_text("utf-8")) if terms_file.exists() else {}
        intents = {i.id: i for i in (load_intent(p.parent) for p in sorted(folder.glob("*/intent.toml")))}
        pack = Pack(folder=folder, terms=terms, intents=intents, **data)
    except (OSError, tomllib.TOMLDecodeError, TypeError) as e:
        raise CatalogError(f"{folder}: {e}") from e
    for intent in intents.values():
        if intent.id != f"{pack.name}/{intent.folder.name}":
            raise CatalogError(f"{intent.folder}: the id must be {pack.name}/{intent.folder.name}, not {intent.id}")
    return pack


def _installed() -> list[Path]:
    """Folders of packs that other installed packages announce."""
    found = []
    for entry in importlib.metadata.entry_points(group=ENTRY_POINT):
        spec = importlib.util.find_spec(entry.value)
        if spec is None or not spec.submodule_search_locations:
            raise CatalogError(f"installed pack {entry.name!r}: can't find the package {entry.value!r}")
        found.append(Path(list(spec.submodule_search_locations)[0]))
    return found


def load_catalog(extra: tuple[Path, ...] = ()) -> Catalog:
    built_in = sorted(p.parent for p in BUILT_IN.glob("*/pack.toml"))
    return _load(tuple(dict.fromkeys(Path(p).resolve() for p in [*built_in, *_installed(), *extra])))


@lru_cache(maxsize=None)
def _load(folders: tuple[Path, ...]) -> Catalog:
    packs = [load_pack(f) for f in folders]
    names = [p.name for p in packs]
    for name in names:
        if names.count(name) > 1:
            raise CatalogError(f"two packs are called {name!r}; rename one")
    return Catalog(packs)


@lru_cache(maxsize=None)
def _check_at(path: Path):
    return _load_module(path, f"claim_check_check_{path.parent.name.replace('-', '_')}").check


def load_check(intent: Intent):
    return _check_at(intent.folder / "check.py")


def load_examples(intent: Intent):
    return _load_module(intent.folder / "examples.py", f"claim_check_examples_{intent.folder.name.replace('-', '_')}")


def load_plain_words() -> set[str]:
    """One shared list. Packs can define terms, but they can't declare a word to be plain."""
    lines = (BUILT_IN / "core" / "plain_words.txt").read_text("utf-8").splitlines()
    return {w for line in lines if not line.startswith("#") for w in line.split()}


def words(text: str) -> list[str]:
    return re.findall(r"[a-z][a-z'-]*", text.lower())


def undefined_words(sentence: str, terms: dict[str, str], plain: set[str]) -> list[str]:
    """Words in a sentence that are neither defined terms nor plain words."""
    text = re.sub(r"\{\w+\}", " ", sentence.lower())
    for term in sorted(terms, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(term)}\b", " ", text)
    return sorted({w for w in words(text) if w not in plain})


def lint(intent: Intent, catalog: dict[str, Intent], terms: dict[str, str], plain: set[str]) -> list[str]:
    """Every rule that can be decided without judgement. Returns the problems found."""
    problems = []
    if not re.fullmatch(r"[a-z]+(-[a-z]+)*/[a-z]+(-[a-z]+)*", intent.id):
        problems.append("id must look like pack-name/intent-name, in lower case")
    vague = sorted(set(words(intent.sentence)) & VAGUE)
    if vague:
        problems.append(f"vague words in the sentence: {', '.join(vague)}")
    unknown = [w for w in undefined_words(intent.sentence, terms, plain) if w not in vague]
    if unknown:
        problems.append(f"words with no definition: {', '.join(unknown)} (add them to terms.toml or reword)")
    used = set(re.findall(r"\{(\w+)\}", intent.sentence))
    for name in sorted(used - set(intent.args)):
        problems.append(f"sentence uses {{{name}}} but there is no such argument")
    for name, arg in intent.args.items():
        if arg.get("kind") not in ARG_KINDS:
            problems.append(f"argument {name}: kind must be one of {sorted(ARG_KINDS)}")
        if not arg.get("meaning"):
            problems.append(f"argument {name}: say what it means")
        if "default" not in arg and not arg.get("setup") and name not in used and not intent.includes:
            problems.append(f"argument {name} is required but the sentence never mentions it "
                            "(setup = true if it only prepares things)")
    if not intent.not_checked:
        problems.append("not_checked is empty: say what a pass does not tell you")
    if not intent.suggest_when:
        problems.append("suggest_when is empty")
    if intent.status not in STATUSES:
        problems.append(f"status must be one of {STATUSES}")
    if intent.status != "tested" and len(set(intent.reviewers)) < 2:
        problems.append(f"status {intent.status!r} needs two named human reviewers")
    if intent.includes:
        missing = [i for i in [*intent.includes, intent.whole] if i not in catalog]
        if missing:
            problems.append(f"includes intents that do not exist: {missing}")
        if not intent.whole or intent.whole in intent.includes:
            problems.append("an intent made of others needs its own check of the whole")
        for child in set(intent.includes) | {intent.whole}:
            if child in catalog:
                if catalog[child].includes:
                    problems.append(f"{child} is itself made of others; only one level is supported for now")
                lost = catalog[child].required - set(intent.args)
                if lost:
                    problems.append(f"{child} needs {sorted(lost)}, which this intent does not ask for")
    else:
        if not (intent.folder / "check.py").exists():
            problems.append("check.py is missing")
        for name, how in intent.sabotage.items():
            if intent.args.get(name, {}).get("kind") != "target" or how not in SABOTAGE:
                problems.append(f"sabotage {name} = {how!r} is not a known sabotage of a target")
        if not intent.sabotage:
            problems.append("sabotage is empty: name a target whose wrong answers must make the check fail")
    if not (intent.folder / "examples.py").exists():
        problems.append("examples.py is missing")
    return problems


def lint_pack(pack: Pack, core: Pack) -> list[str]:
    problems = []
    terms = pack.terms
    if pack is not core:
        problems += [f"term {t!r} already has a meaning in core" for t in sorted(set(terms) & set(core.terms))]
    if not pack.intents:
        problems.append("the pack has no intents")
    for term, meaning in terms.items():
        vague = sorted(set(words(meaning)) & VAGUE)
        if vague:
            problems.append(f"term {term!r}: vague words in the definition: {', '.join(vague)}")
        if set(words(term)) & VAGUE:
            problems.append(f"term {term!r} is itself a vague word")
    return problems
