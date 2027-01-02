# For AI coding agents

You are working in someone's project and wonder if claim-check helps. This page is meant to be enough: whether it fits, how
to set it up without questions, how to read the answer, and what to tell your user. It is about `yaitsmesj/claim-check` on GitHub;
other projects have similar names.

It answers one question, how sure can your user be about AI-built work, with two tools. Use one or both.

| Tool | The question | Fits when |
|---|---|---|
| [Claim checks](#does-it-fit) | Does the code do what was asked? | Behaviour that a program can test |
| [Multi-model review](#multi-model-review) | Which models and people reviewed the change, and what did nobody see? | Changes in git that an AI writes or reviews |

## Does it fit?

The claim checks are ready-made. A program gives the verdict, not an AI. It calls the code through a small file that you write.

| Good fit | Not a fit |
|---|---|
| Sign-in, sessions, password reset | How a page looks, layout, wording, a static or marketing site |
| Payments and refunds, with a pretend provider | Code you can't call from a test |
| Caches with a lifetime | Whether the request itself was a good idea |
| File uploads | Speed, load, security audits |
| Failures and retries of something you depend on | A promise with no matching sentence in `claim-check list` |
| Settings, filters, sorting, paging through a list, export and import | |

The code can be in any language. The tool needs Python 3.11 or newer and has no other dependencies. For a promise that
doesn't fit, write an ordinary test. If nothing fits, don't add claim-check.

## Install

Whether to add a tool is your user's decision. If they asked for claim-check, or asked you to choose and add a tool,
go on. Otherwise ask first.

The package is called `claimchecks` and the command is `claim-check`. `claimcheck` on PyPI is
another project. This address works with pip, uv and pipx. `git+https://` works with pip only, because uv can't read this
kind of git repository.

```bash
pip install "claimchecks @ https://github.com/yaitsmesj/claim-check/archive/refs/tags/v0.2.1.zip"
```

```bash
uv add --dev "claimchecks @ https://github.com/yaitsmesj/claim-check/archive/refs/tags/v0.2.1.zip"
```

In a uv project, write `uv run claim-check` wherever this page says `claim-check`. To check once and leave the project's own
files alone, use a virtual environment of its own instead.

This address keeps one version. The newest one is on the [releases page](https://github.com/yaitsmesj/claim-check/releases).
For changes that have no version yet, use `.../archive/COMMIT.zip`.

## Set up

1. Write down each promise in the request.
2. Find the checks: `claim-check suggest REQUEST.md` (or the text itself), then `claim-check show <intent>`. Word matching
   suggests too much. Use an intent only if its sentence is what was asked for.
3. Write the two files, in the folder where they should stay:

   ```bash
   claim-check start payments --adapter python
   ```

   Name every pack (`cache`, `payments`, `failures`, `signin`, `uploads`) and intent (`core/sorted-by`) that you need at once,
   because it never replaces a file. Use `python` or `node`. For another language, see [adapters](adapters.md).
4. In `claims.toml`, fill in each `TODO` and delete claims nobody asked for. A promise without a check goes in `no_check`.
   Looks, wording and product choices go in `left_to_you`. Something that was never built is a result already: report it first.
5. In the adapter, call the real code. Replace only the outside world: the clock, the payment provider, the mail service.
   An unfinished adapter can't pass, but a filled-in one that calls the wrong code can. Keep it short enough to read.
6. Run `claim-check run claims.toml`.

A filled-in adapter: [Python](../examples/python-cache/my_adapter.py), [JavaScript](../examples/node-payments/adapter.js).

## Read the answer

| Exit code | Meaning | What to do |
|---|---|---|
| 0 | Every claim passed | Report it, with what was not checked |
| 1 | A claim failed (also when another one has no answer) | Decide whether the code or the adapter is wrong, and say which. Never change a claim just to get a pass |
| 2 | Something has no answer | A program that stopped, a time limit, a mistake in the claims file or in an option. Never a pass |

For a script, use `claim-check run claims.toml --format json`:

```json
{
  "request": "Charge a card, refund up to what was paid",
  "claims": [
    {
      "intent": "payments/refund-within-charge",
      "about": "Refunds never exceed what was paid",
      "sentence": "the exact sentence that was checked",
      "verdict": "failed",
      "detail": "after a refund of 300 from 500, a refund of 201 was accepted",
      "cases": 2,
      "parts": []
    }
  ],
  "no_check": ["Two charges at the same moment."],
  "left_to_you": ["Who may refund, and until when."]
}
```

A `verdict` is `passed`, `failed` or `could not run`. Claims also have `pack`, `version`, `status` and `touched` (what was
called). When the claims file itself can't be read, the code is 2, standard output is empty and the reason is on standard
error.

## On every pull request

Commit the claims file and the adapter. The simplest way is one more step in the CI that the project has, after it installs
its packages:

```yaml
      - run: claim-check run claims.toml   # uv: uv run --locked claim-check run claims.toml
```

There is also [an action](get-started.md#6-run-it-on-every-pull-request), which writes the report to the summary of the run. Use
the same version of it as the one you installed. A failed claim makes the job fail, so tell your user if it is red from the first day.

## Multi-model review

`claim-check reviews --base origin/main` needs no files and no adapter. It reads *review notes*, one line for each review, from
commit messages, and shows how many independent reviewers looked, which changed files nobody saw, and which risky files (sign-in,
payments, workflows) had too few. Models of one maker count as one reviewer.

If you reviewed a change, write down what you really did, and put the line in the commit message:

```bash
claim-check note --model YOUR-MODEL --saw src/login.py,src/prices.py --verdict approve
```

- Write a note only for a review that happened, with only the files you read, and only under your own model. Never write one
  for another model or a person.
- Write none for a change that you wrote. The report can't know that, and would count you as a reviewer.
- For a model it doesn't know, add `--family` with the maker's name.
- No notes means that nothing is known. It doesn't mean that nobody looked.
- Exit code: 0 even with gaps, 1 for a gap with `--strict`, and 2 when git or a file can't be read. A note that can't be read is
  only listed under Problems. `--format json` is there too.
- To see it on every pull request, use [the workflow](review-notes.md#on-every-pull-request).

## Tell the next agent

If your user wants later agents to keep using it, add this to the project's `AGENTS.md` or `CLAUDE.md`:

```markdown
## Checking behaviour

`claims.toml` lists what was promised, and `my_adapter.py` connects it to the code.
After changing that code, run `claim-check run claims.toml` (with uv: `uv run claim-check run claims.toml`). 0: all passed. 1: a claim failed. 2: no answer, never a pass.
Fix the code, not the claim. New promise: add a claim, or list it under `no_check`.
Report what failed, what nobody checked and what a person has to decide.
After you review a change that you did not write, add the line from `claim-check note` to the commit message, with only the files
you read.
```

Leave out the part that your user doesn't use.

There is also a [skill](../skills/claim-check/SKILL.md), and a [plugin](get-started.md#7-let-your-ai-use-it-too) that holds it for
Claude Code and Codex. Or copy its folder to where the project keeps skills, such as `.claude/skills/` or `.agents/skills/`.

## What to tell your user

- A pass means "tested on these inputs". It is not proof, and it doesn't cover `no_check`.
- You chose the claims and wrote the adapter, so they should read both. They are short.
- It is version 0.2, with no outside reviewers yet.
- It misses bugs, and some alarms are false. On 30 random bugs from real Python projects, claims written without seeing the
  bug caught 12. The fixed code was still flagged in 15 of 30, and 4 to 6 of those were
  false alarms. For code that computes an answer, only `core/listed-results` helps, and about as much as
  ordinary tests do. [Everything we measured](evidence.md).
- The review report repeats what the notes say. Anyone can type a note, and nothing proves that a review happened. A second
  AI reviewer helped in [our measurement](evidence.md#do-two-model-families-miss-different-problems); one from another maker added about as much as one from the same maker.
- It adds to the project's own tests. It doesn't replace them.
