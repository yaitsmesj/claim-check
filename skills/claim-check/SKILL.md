---
name: claim-check
description: Check finished code against what the user asked for, using small exact claims and ordinary programs instead of your own opinion. Use after building or changing something common, such as a login, payments, a cache, uploads, retries, settings, search, sorting, paging or export, or when the user asks "did you really do it?" or "how do I know this works?". Also shows which AI models and people reviewed a change, and which files nobody reviewed. Not for looks, wording or static pages, and not a replacement for the project's own tests.
---

# claim-check

You wrote the code, so your opinion that it works is weak evidence. Let a program decide what a program can decide, and say
plainly what is left.

## Steps

1. **See if it applies.** It checks code that a program can call. If the whole request is about looks, wording or documents, stop
   here, check it by hand and report as in step 8.
2. **List the promises** in the user's request in your own words. Include the ones they would be upset to miss. Something that
   was never built is a result already: report it first.
3. **Find the tool.** Run `claim-check --version`. If it is missing, install it only if the user asked for it or says yes. It
   needs Python 3.11 or newer and no other packages. The package is called `claimchecks`:
   - pip: `pip install "claimchecks @ https://github.com/yaitsmesj/claim-check/archive/refs/tags/v0.2.1.zip"`
   - uv: `uv add --dev "claimchecks @ https://github.com/yaitsmesj/claim-check/archive/refs/tags/v0.2.1.zip"`
   - For a check that should leave the project's own files alone: `uvx --from` or a virtual environment of its own, and that
     address without `claimchecks @`.
4. **Match them.** Use `claim-check list`, `claim-check suggest "<request or file>"` and `claim-check show <intent>`. Read the
   exact sentence. Use an intent only if its sentence is what the user meant. If none is, stop here, say so, and write
   ordinary tests.
5. **Write `claims.toml`.** `claim-check start <packs and intents> --adapter python` (or `node`) writes it, with an adapter to
   fill in. Name all you need at once. Delete claims nobody asked for.
   - A promise with no fitting intent goes in `no_check`. Never leave it out, and never bend an intent to cover it.
   - Looks, wording and product choices go in `left_to_you`.
6. **Fill in the adapter** so that it calls the user's real code. Do not copy logic into it, and do not catch errors in it.
   Replace only the outside world: the clock, the payment provider, the mail service.
7. **Run** `claim-check run claims.toml`. Exit code 0: all passed. 1: a claim failed. 2: something has no answer, which is
   never a pass. `--format json` is there for scripts.
   If something fails, find out whether the code or the adapter is wrong, and say which. Fix the code, unless you were only
   asked to check. Never change the claim, the inputs or the adapter just to get a pass.
8. **Report** in this order: what is missing, what failed or could not run, what nobody checked, what the user has to decide,
   what passed.

## Who reviewed it?

When the user asks who or which models looked at a change, or what nobody reviewed, run `claim-check reviews --base origin/main`.
It reads one-line review notes from the commit messages. It needs no claims file.

After you review a change that you did not write, offer to add the line that `claim-check note --model <yours> --saw <files you read> --verdict approve`
prints (or `changes`, `comment`) to the commit message. Only for a review that happened, and only under your own model. The
report can't know who wrote the change, so a note about your own work would count as a reviewer. A note is a claim, not proof.

## Words to use

- A pass means "tested on these inputs", never "proven", "correct" or "secure".
- "Could not run" is not a pass.
- Ask the user to read the claims and the adapter. They are short, and everything rests on them.

More, including pull requests and the text for a project's `AGENTS.md`:
[guide for agents](https://github.com/yaitsmesj/claim-check/blob/main/docs/for-agents.md).

Running claims runs code. Use a test copy with pretend services, and never real accounts, real money or production data.
