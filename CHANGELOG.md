# Changelog

## Not released yet

- The skill can be added to Claude Code as a plugin: `/plugin install claim-check --marketplace yaitsmesj/claim-check`.
- Review notes ([docs](docs/review-notes.md)): a one-line format, as a commit trailer or a comment, that says which model
  family reviewed which files. `claim-check reviews` shows the gaps on three axes: how many families, which files they
  saw, and which risky files have too few. `claim-check note` writes a note. Nothing asks an AI.
- The action can show reviews on every pull request (`reviews: "true"`), in the summary and in one comment.
  `claim-check reviews --each` gives one row per change on a branch, and a badge. This repository uses both on itself.
- New intent `signin/taken-name-kept`: signing up with a name that is taken doesn't give away the account. The shop uses it.

## 0.1.0

First version: 47 intents in six packs (`core`, `cache`, `payments`, `failures`, `signin`, `uploads`), the gate, claims files, reports, and
adapters for Python, commands, sessions in any language and websites. A GitHub action, a skill for coding assistants, and a
small shop with 29 mistakes to plant.
