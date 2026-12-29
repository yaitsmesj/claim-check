# Changelog

## Not released yet

- **Review breadth, 0 to 5**, at the top of `claim-check reviews` and of the comment on a pull request: how many different AI makers
  and people read all of a change, what is still open, and who would raise it most
  ([how](docs/review-notes.md#how-broad-was-the-review)). Reviews with GitHub's own button count, and a maintainer can count a
  stranger's review with `Review-Accept: name`.
- Issues say who they suit, what they need and who should review the result ([how](docs/pick-an-issue.md)). `claim-check issues`
  lists the ones that suit you.
- Review notes ([docs](docs/review-notes.md)): a one-line format, as a commit trailer or a comment, that says which model
  family reviewed which files. `claim-check reviews` shows the gaps on three axes: how many families, which files they
  saw, and which risky files have too few. `claim-check note` writes a note. Nothing asks an AI.
- The action can show reviews on every pull request (`reviews: "true"`), in the summary and in one comment.
  `claim-check reviews --each` gives one row per change on a branch, and a badge. This repository uses both on itself.
- New intent `signin/taken-name-kept`: signing up with a name that is taken doesn't give away the account. The shop uses it.
- `claim-check run` no longer stops with a crash when a failing input has letters that the terminal can't show. Found in
  [issue 18](https://github.com/yaitsmesj/claim-check/issues/18), fixed by
  [@jeremyjpj0916](https://github.com/jeremyjpj0916). `claim-check reviews` and `note` do the same.
- `claim-check reviews` gives one clear line when it runs outside a git repository or doesn't know a branch.

## 0.1.0

First version: 47 intents in six packs (`core`, `cache`, `payments`, `failures`, `signin`, `uploads`), the gate, claims files, reports, and
adapters for Python, commands, sessions in any language and websites. A GitHub action, a skill for coding assistants, and a
small shop with 29 mistakes to plant.
