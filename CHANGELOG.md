# Changelog

## 0.2.0

claim-check now also shows who reviewed a change, and what nobody looked at. It is also stricter: several kinds of broken
code that could pass before no longer do.

**How well does it work?** It misses more than it finds, so use it next to your own tests, not instead of them:

- Of 30 real bugs from public Python projects, it noticed 12. After the fix, 4 to 6 of the 30 still got a false alarm.
- Of 38 AI answers that look done but are wrong, it noticed 6. Ordinary tests noticed 26, and an AI that read the code 31.
- On 40 new tasks of that kind, with the new check `core/listed-results`, it noticed 23. Ordinary tests noticed 23 too.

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
- **A new check for sign-up,** `signin/taken-name-kept`: signing up with a name that is taken must not give away the account.
- **A new check for plain wrong answers,** `core/listed-results`: for each input you list, the code returns the result you wrote
  next to it. It asks where those results come from.
- **A new pack for web pages,** `web`. Its first check, `web/form-labels`, looks for form fields without a label.
- **For people who write checks:** a bug that a check misses can go in `missed()` in `examples.py`. `claim-check gate` then passes
  and counts it. Once the check catches it, the gate asks to move it to `bugs()`.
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
