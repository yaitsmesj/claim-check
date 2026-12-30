# Changelog

## Not released yet

- **Review breadth, 0 to 5**, at the top of `claim-check reviews` and of the comment on a pull request: how many different AI makers
  and people read all of a change, what is still open, and who would raise it most
  ([how](docs/review-notes.md#how-broad-was-the-review)). Reviews with GitHub's own button count, and a maintainer can count a
  stranger's review with `Review-Accept: name`.
- Issues say who they suit, what they need and who should review the result ([how](docs/pick-an-issue.md)). `claim-check issues`
  lists the ones that suit you.
- The skill can be added to Claude Code as a plugin: `/plugin install claim-check --marketplace yaitsmesj/claim-check`.
- Review notes ([docs](docs/review-notes.md)): a one-line format, as a commit trailer or a comment, that says which model
  family reviewed which files. `claim-check reviews` shows the gaps on three axes: how many families, which files they
  saw, and which risky files have too few. `claim-check note` writes a note. Nothing asks an AI.
- The action can show reviews on every pull request (`reviews: "true"`), in the summary and in one comment.
  `claim-check reviews --each` gives one row per change on a branch, and a badge. This repository uses both on itself.
- New intent `signin/taken-name-kept`: signing up with a name that is taken doesn't give away the account. The shop uses it.
- New intent `core/listed-results`: for each input you list, the code returns the result you wrote next to it. It asks
  where those results come from. Until now nothing here looked at a plain wrong answer
  ([issue 19](https://github.com/yaitsmesj/claim-check/issues/19)).
- `claim-check start <pack> --adapter python` (or `node`) writes the claims file and an adapter to fill in. An unfinished
  adapter can't pass. It takes several packs and intents at once.
- A [guide for AI agents](docs/for-agents.md): fit, install, exit codes and JSON. The first score on bugs of real projects:
  [12 of 30 noticed](docs/evidence.md). The README and the guides present two main parts: claim checks
  and multi-model review.
- `claim-check suggest` also takes a file with the request, and says so when nothing fits. Parts of a bigger intent are no
  longer listed twice.
- A mistake in an adapter, such as a wrong name, no longer counts as a refusal in `core/setting-unknown-refused` and
  `core/same-output-as-before`. `core/input-unchanged` and `core/secret-not-in-output` no longer pass for a session, which
  can't show what they look for.
- `claim-check run --help` explains the exit codes. A failure after many steps says when earlier steps are left out.
- `payments/charge-and-refund` takes `amounts` and `cache/basic-cache` takes `keys`, like the smaller intents in them.
- `claim-check run` no longer stops with a crash when a failing input has letters that the terminal can't show. Found in
  [issue 18](https://github.com/yaitsmesj/claim-check/issues/18), fixed by
  [@jeremyjpj0916](https://github.com/jeremyjpj0916). `claim-check reviews` and `note` do the same.
- `claim-check reviews` gives one clear line when it runs outside a git repository or doesn't know a branch.
- A bug that a check misses can go in `missed()` in `examples.py`. `claim-check gate` counts it as known to slip through and
  passes. Once the check catches it, the gate asks to move it to `bugs()`.

## 0.1.0

First version: 47 intents in six packs (`core`, `cache`, `payments`, `failures`, `signin`, `uploads`), the gate, claims files, reports, and
adapters for Python, commands, sessions in any language and websites. A GitHub action, a skill for coding assistants, and a
small shop with 29 mistakes to plant.
