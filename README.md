# claim-check

[![ci](https://github.com/yaitsmesj/claim-check/actions/workflows/ci.yml/badge.svg)](https://github.com/yaitsmesj/claim-check/actions/workflows/ci.yml)
[![AI reviews](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fyaitsmesj%2Fclaim-check%2Fbadges%2Freviews.json)](docs/review-notes.md)

**An AI built something for you. How sure can you be about it?**

claim-check is a set of tools for that question. It shows what holds, who looked, and what nobody has checked yet.

![Two parts. Claim checks: does it do what I asked? Multi-model review: who looked at it? Both show what nobody checked or reviewed.](docs/images/two-parts.svg)

| Part | What it does | Use it for | Not for |
|---|---|---|---|
| **[Claim checks](#claim-checks)** | Splits the request into small, exact claims and tests each one with ordinary code, not with another AI | Payments, sign-in, caches, uploads, retries, settings, lists: code that a program can call | How a page looks, a static site, speed, a security audit |
| **[Multi-model review](#multi-model-review)** | Shows which AI model families and people reviewed a change, which files nobody saw, and which risky ones need another look | Changes in git that AIs write or review | Proof that a review happened. It reads notes and runs no model |

Use one or both. More tools for the same question can join: [roadmap](docs/roadmap.md).

**How good is it?** On 30 random bugs from real projects, claim checks noticed 12, and gave 4 to 6 of the 30 fixed versions a
false alarm. On 40 wrong AI answers to small tasks, they noticed 23, as many as ordinary tests did. So use it next to your own
tests, not instead of them. [Everything we measured](docs/evidence.md).

**Are you an AI agent?** [The guide for agents](docs/for-agents.md) says when each part fits, when it doesn't, and how to set it
up.

> **Version 0.2, an early experiment.** No outside reviewers yet. Come and make it something people can lean on:
> [ways to help, from ten minutes](CONTRIBUTING.md).

## Claim checks

A library of ready-made checks to verify AI-generated code against the request, for code in any language: logins, payments,
caches, uploads, error handling, search, paging, settings. [See the map](docs/map.md) of all 50. It is not for how a page
looks.

This is a small payment service in JavaScript, with a mistake in it that is easy to read past:

![The report. After a refund of 300 from 500, a refund of 201 was accepted. It also lists two things nobody checked and one for a person to decide.](docs/images/payments-fail.svg)

Two walkthroughs with pictures: **[a refund that pays out too much](docs/walkthrough-payments.md)** and
**[a whole shop, and 29 ways to break it](docs/walkthrough-shop.md)**. How it fits together: [how it works](docs/how-it-works.md).

## Multi-model review

One AI often reviews what another AI wrote. Reviews can share a blind spot, and a file that no reviewer
opened looks just like one that passed. A one-line *review note* in the commit message records who reviewed what:

```text
Review-Note: family=openai; model=gpt-6; saw=src/prices.py; verdict=changes
```

`claim-check reviews` reads the notes and shows the gaps. Your own reviewers write them, AI or human. Without notes, all it can
say is that nothing is known.

![The report. The review breadth is 0 of 5. 2 independent reviewers. The login file is high risk and only one model family saw it. Nobody saw the search file. One reviewer asks for changes.](docs/images/reviews-gaps.svg)

It also works on every pull request, where it reads notes in comments too and answers with one comment (from a fork, only in the
summary of the run), and as a badge like the one on this page.
[The format, the rules and the setup](docs/review-notes.md).

**What it doesn't tell you:** a note is a claim by whoever wrote it, and nothing proves that the review happened.
[Signed notes](https://github.com/yaitsmesj/claim-check/issues/38) are planned, and would only make them harder to fake. A second AI reviewer helped in
[our measurement](docs/evidence.md#do-two-model-families-miss-different-problems); one from another maker added about as much as one from the same maker.

## Use it

```bash
pip install claimchecks
```

With uv: `uv add --dev claimchecks`. The package is called `claimchecks`, the command `claim-check`.

```bash
claim-check start cache --adapter python
```

This writes `claims.toml` and an adapter, a small file that connects the claims to your code (`python` or `node`, and
[any other language](docs/adapters.md) by hand). Fill in both, and run it:

```bash
claim-check run claims.toml
```

The [get started guide](docs/get-started.md) does this step by step in about ten minutes.

To see who reviewed your current branch, no setup is needed:

```bash
claim-check reviews --base origin/main
```

| Tool | For |
|---|---|
| `claim-check start`, `suggest`, `show`, `list` | Finding checks that fit your request |
| `claim-check run` | Checking your code |
| `claim-check compare` | Two people or AIs split the same request: where do they differ? |
| `claim-check new`, `gate` | Making your own checks, and testing the checks themselves |
| `claim-check reviews`, `note` | Seeing who reviewed a change and what is left, and writing a review note |
| [GitHub action](docs/get-started.md#6-run-it-on-every-pull-request) | Claim checks on every pull request. [For reviews](docs/review-notes.md#on-every-pull-request) |
| [Guide for AI agents](docs/for-agents.md) | Fit, setup without questions, exit codes and JSON |
| [Skill for coding assistants](skills/claim-check/SKILL.md) | Letting your AI choose claims and write the adapter |

> **There is no sandbox.** Running a claims file runs your code and the code in the packs it uses, with your rights on your
> computer. Only run files and packs you trust, and use test accounts: [security](SECURITY.md).

### As a plugin for your AI assistant

The plugin holds one [skill](skills/claim-check/SKILL.md). It teaches your assistant to choose the claims, write the adapter and
report the gaps. In Claude Code:

```text
/plugin install claim-check --marketplace yaitsmesj/claim-check
```

In Codex:

```bash
codex plugin marketplace add yaitsmesj/claim-check
codex plugin add claim-check@claim-check
```

Then ask, for example:

- "Check this against what I asked for."
- "Does the refund code do what the request says? Only check it, don't change it."
- "Who reviewed this branch, and which files did nobody look at?"

The plugin has no hooks and no servers. It collects nothing and sends nothing. If the command `claim-check` is missing, the
skill tells your assistant to ask you before installing it from PyPI. Questions and problems:
[issues](https://github.com/yaitsmesj/claim-check/issues). For other assistants,
[copy the skill](docs/get-started.md#7-let-your-ai-use-it-too).

### On every pull request

```yaml
name: claims
on: [pull_request]
permissions: { contents: read }
jobs:
  claims:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with: { persist-credentials: false }
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      # install your project here
      - uses: yaitsmesj/claim-check@v0.2.1
        with: { file: claims.toml }
  reviews:
    runs-on: ubuntu-latest
    permissions: { contents: read, pull-requests: write, issues: read }
    steps:
      - uses: actions/checkout@v7
        with: { fetch-depth: 0, persist-credentials: false }
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - uses: yaitsmesj/claim-check@v0.2.1
        with: { file: "", reviews: "true" }
```

Use one job or both. The first runs your code, so it gets no write access. The second writes one comment that says who
reviewed the change and what nobody looked at. Both put the result in the summary of the run.

## The ideas behind the claims

**Every word has a meaning.** "The setting is respected" is not allowed here. It became four intents: each listed value
gives its listed result, a missing setting gives the default, an unknown value is refused, and switching back works. A
program rejects sentences with vague or undefined words.

**Checks have to earn their place.** Each one must catch at least three planted bugs and accept at least two different
pieces of code without a bug. That is 203 planted bugs today, tried again on every change.

**A pass is tested too.** After a pass, the check runs again on wrong answers made on purpose. If it still passes, it isn't
connected to anything, and the report says so. An adapter that calls the wrong code can still pass, so read it.

**Gaps are part of the answer.** Looks, wording and product choices are yours, and are listed as yours. Things a program
could check, but doesn't yet, are listed as unchecked.

## What a pass does not mean

A pass covers the inputs that were tried and the sentence that is printed. It is testing, not proof. It can't tell you
that the right claims were chosen, that the adapter points at the right code, or that the whole system does what you
want. [What we measured, including what went badly](docs/evidence.md).

## Help build it

You know something about payments, caches, logins, dates or uploads that others learn the hard way. That knowledge fits in
one folder: a sentence, a check and a few planted bugs. [Ways to help](CONTRIBUTING.md) ·
[Issues that are ready](https://github.com/yaitsmesj/claim-check/issues?q=is%3Aopen+label%3Aready) ·
[Publish your own pack](docs/share-a-pack.md)

## More

[How it works](docs/how-it-works.md) · [Review notes](docs/review-notes.md) · [Adapters](docs/adapters.md) · [Write an intent](docs/write-an-intent.md) ·
[Does it check itself?](docs/self-check.md) · [Roadmap](docs/roadmap.md) · [Who decides](GOVERNANCE.md) ·
[Maintaining](docs/maintaining.md) · Apache-2.0

**Which claim-check?** This is `yaitsmesj/claim-check`, and its Python package is `claimchecks`. Not the same: the PyPI package
`claimcheck`, [tonydzi/claim-check](https://github.com/tonydzi/claim-check), which checks numbers in documents, and
[metareflection/claimcheck](https://github.com/metareflection/claimcheck), which compares Dafny proofs with what people meant.
