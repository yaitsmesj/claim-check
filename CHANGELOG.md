# Changelog

## Not released yet

**New**

- `signin/reset-code-many-values`: asks for 300 reset codes and counts the characters that really change from code to code. It
  fails when a code comes twice, or when a program could try them all, such as six digits
  ([#3](https://github.com/yaitsmesj/claim-check/issues/3)).

**Fixed**

- `cache/change-shows-up` no longer fails a cache that only takes numbers and refuses empty text.

## 0.2.1

A claim that compares two versions of a library could pass when it should not. This version fixes that.

**Fixed**

- Two versions of a library no longer pass as the same. A program that a claim starts used to see the Python packages installed
  next to claim-check, and could load those in place of its own. If you compare two versions, run those claims again
  ([#75](https://github.com/yaitsmesj/claim-check/issues/75)).

**What may change for you**

- A program that a claim starts now gets your own `PYTHONPATH`, without the folder of the claims file. A Python adapter in
  another folder, such as `tools/adapter.py`, may need that folder in `PYTHONPATH` to import your code.
  `python:module:function` works as before.

## 0.2.0

claim-check now also shows who reviewed a change, and what nobody looked at. It is also stricter: several kinds of broken
code that could pass before no longer do.

**How well does it work?** It misses many bugs, so use it next to your own tests, not instead of them:

- Of 30 real bugs from public Python projects, it noticed 12. After the fix, 4 to 6 of the 30 still got a false alarm.
- Of 40 wrong AI answers to small tasks, it noticed 23, as many as ordinary tests. It flagged 3 of 40 right answers, the
  tests 2. That is with the new `core/listed-results`. Without it, on 38 other tasks, it noticed 6, ordinary tests 26, and an
  AI that read the code 31.

[How we measured, and more](docs/evidence.md)

**What may change for you**

- Your claims files from 0.1.0 still work, but a claim that passed by mistake can now fail or say "could not run".
- A claim about an async function or a generator says "could not run", because calling it runs nothing yet.
- Everything a claim started ends with it, also a server. A claim can't read from the keyboard.
- The GitHub action stops on a typing mistake such as `strict: yes`. Before, that quietly turned the option off.

**New**

- **Multi-model review:** a one-line note says which AI model family, or which person, reviewed which files.
  `claim-check reviews` starts with a number from 0 to 5 that says how widely a change was reviewed. Below it are the gaps, and
  who would raise the number most. More reviewers means more eyes, not a right change, and a note doesn't prove that the
  review happened. [How it works](docs/review-notes.md)
- **On every pull request:** the GitHub action can show this in the summary and in one comment (`reviews: "true"`).
  `claim-check reviews --each` lists every change on a branch, and makes a badge.
- **Quicker to start:** `claim-check start <pack> --adapter python` (or `node`) writes the claims file and an adapter to fill
  in. `suggest` also reads a file, and says so when nothing fits. `run --help` explains the exit codes.
- **For AI agents:** [a guide](docs/for-agents.md), and the skill as a Claude Code plugin:
  `/plugin install claim-check --marketplace yaitsmesj/claim-check`
- **For people who want to help:** our issues say who they suit, and `claim-check issues` lists the ones that suit you.
  When a check misses a bug, you can send in just that bug, as `missed()` in `examples.py`.
- **A new check for plain wrong answers,** `core/listed-results`: you list inputs, and the answers that the request asks for.
  The code must give those. It is as good as your list.
- **A new pack for web pages,** `web`. Its first check, `web/form-labels`, looks for form fields without a label.
- **A new check for sign-up,** `signin/taken-name-kept`: signing up with a name that is taken must not give away the account.
- `payments/charge-and-refund` takes `amounts`, and `cache/basic-cache` takes `keys`.

**Fixed**

- Broken code no longer passes when it changes its input in place, when it writes a secret through a logger or another
  program, or when an adapter has a mistake such as a wrong name.
- A run no longer leaves programs behind, and an answer is used as soon as it is there.
- `claim-check run` no longer crashes when a failing input has letters that the terminal can't show. Files saved by Windows
  tools can be read.
- The check of upload names tries one more way out of the folder, and `signin/own-data-only` tries an empty session.
- A failure after many steps says when earlier steps are left out.

**Thank you** to the first four people from outside who helped:
[@jeremyjpj0916](https://github.com/jeremyjpj0916) ([#27](https://github.com/yaitsmesj/claim-check/pull/27)),
[@SuNeK9](https://github.com/SuNeK9) ([#71](https://github.com/yaitsmesj/claim-check/pull/71)),
[@Fr0styBox](https://github.com/Fr0styBox) ([#73](https://github.com/yaitsmesj/claim-check/pull/73)) and
[@Sinan2114](https://github.com/Sinan2114) ([#78](https://github.com/yaitsmesj/claim-check/pull/78)).

## 0.1.0

First version: 47 intents in six packs (`core`, `cache`, `payments`, `failures`, `signin`, `uploads`), the gate, claims files, reports, and
adapters for Python, commands, sessions in any language and websites. A GitHub action, a skill for coding assistants, and a
small shop with 29 mistakes to plant.
