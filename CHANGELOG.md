# Changelog

## 0.2.0

claim-check now also shows who reviewed a change, and what nobody looked at. It is also stricter: several kinds of broken
code that could pass before no longer do.

**How well does it work?** On 30 real bugs from public Python projects it noticed 12. In 15 of the 30 it still flagged
something after the fix. It is an early experiment, and a pass is not proof. [All measurements](docs/evidence.md)

**What may change for you**

- Your claims files from 0.1.0 still work, but a claim that passed by mistake can now fail or say "could not run".
- A claim about an async function or a generator says "could not run", because calling it runs nothing yet.
- Everything a claim started ends with it, also a server. A claim can't read from the keyboard.
- The GitHub action stops on a typing mistake such as `strict: yes`. Before, that quietly turned the option off.

**New**

- **Multi-model review:** a one-line note says which AI model family, or which person, reviewed which files.
  `claim-check reviews` shows the gaps: too few kinds of reviewers, files nobody saw, and risky files that want more eyes.
  A note is a claim: nothing proves that the review happened. [How it works](docs/review-notes.md)
- **On every pull request:** the GitHub action can show those gaps in the summary and in one comment (`reviews: "true"`).
  `claim-check reviews --each` lists every change on a branch, and makes a badge.
- **Quicker to start:** `claim-check start <pack> --adapter python` (or `node`) writes the claims file and an adapter to fill
  in. `suggest` also reads a file, and says so when nothing fits. `run --help` explains the exit codes.
- **For AI agents:** [a guide](docs/for-agents.md), and the skill as a Claude Code plugin:
  `/plugin install claim-check --marketplace yaitsmesj/claim-check`
- **A new check for sign-up,** `signin/taken-name-kept`: signing up with a name that is taken must not give away the account.
- `payments/charge-and-refund` takes `amounts`, and `cache/basic-cache` takes `keys`.

**Fixed**

- Broken code no longer passes when it changes its input in place, when it writes a secret through a logger or another
  program, or when an adapter has a mistake such as a wrong name.
- A run no longer leaves programs behind, and an answer is used as soon as it is there.
- `claim-check run` no longer crashes when a failing input has letters that the terminal can't show. Files saved by Windows
  tools can be read.
- A failure after many steps says when earlier steps are left out.

**Thank you** to our first contributors from outside: [@jeremyjpj0916](https://github.com/jeremyjpj0916) for the letters
that a terminal can't show ([#27](https://github.com/yaitsmesj/claim-check/pull/27)), and
[@SuNeK9](https://github.com/SuNeK9) for a planted bug that makes the check of upload names stronger
([#71](https://github.com/yaitsmesj/claim-check/pull/71)).

## 0.1.0

First version: 47 intents in six packs (`core`, `cache`, `payments`, `failures`, `signin`, `uploads`), the gate, claims files, reports, and
adapters for Python, commands, sessions in any language and websites. A GitHub action, a skill for coding assistants, and a
small shop with 29 mistakes to plant.
