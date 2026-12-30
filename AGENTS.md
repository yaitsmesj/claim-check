# Instructions for AI agents

**Using claim-check in another project?** Read [docs/for-agents.md](docs/for-agents.md): claim checks (does it do what was
asked?), multi-model review (which models looked at it?), when each fits, setup, exit codes, and what to tell your user.

**Working on this repository?**

- Set up: `pip install -e .` (Python 3.11 or newer, nothing else to install). Tests: `python -m unittest discover -s tests`.
- Before a pull request, run the command under "Before you open a pull request" in [CONTRIBUTING.md](CONTRIBUTING.md).
- No dependencies. `claim_check/core.py` decides what counts as a pass: change it only if the issue asks for that.
- Intents need planted bugs and correct examples: [write an intent](docs/write-an-intent.md).
- Short sentences and plain words, in the docs and in messages. Never write "proven", "correct" or "secure" about a pass.
- Commit and pull request titles: short, and what changed in the project. Never put a person's tasks, approvals or accounts in a
  title, description, issue, comment or doc.
- Say in the pull request that an AI helped and what you did not check. Don't add yourself to `reviewers`: that is for
  people.
- Don't edit `docs/map.md` or the pictures by hand. Programs in `tools/` make them.
