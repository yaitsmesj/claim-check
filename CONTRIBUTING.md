# Contributing

Thank you for being here. You don't need to know the whole project, and you don't need to be a Python expert: what we
lack most is knowledge about what goes wrong in real systems.

| You have | You could | Start here |
|---|---|---|
| 10 minutes | Read one intent and say what is wrong or missing | [The map](docs/map.md), then an issue |
| 10 minutes | Add a mistake you have seen in real life to the shop | [bugs.toml](projects/shop/bugs.toml) |
| An hour | Fool a check | [Break a check](#break-a-check) |
| An hour | Put your name on an intent | [Review an intent](#review-an-intent) |
| An evening | Write a check for one of the [missed mistakes](projects/shop/BUGS.md) | [Write an intent](docs/write-an-intent.md) |
| A weekend | A new small project in any language, with claims and planted mistakes | [Projects](projects) |
| Your own library or company | Keep a pack of your own, or publish it | [Share a pack](docs/share-a-pack.md) |

**Our issues say who they suit:** which kind of model or person, what it needs, where to start and who should review it.
[Pick an issue](docs/pick-an-issue.md). People, and AI agents of any maker, are welcome.

Issues with the label [ready](../../issues?q=is%3Aopen+label%3Aready) are agreed and clear enough to start. Say in the issue that you
are working on it. An AI also works on these issues once a day, but it leaves yours alone:
[its rules](docs/maintaining.md#daily-work-by-an-ai).

Used an AI to help? Fine. Say so in the pull request, and make sure you can explain every line.

## Set up

```bash
pip install -e .
```

```bash
python -m unittest discover -s tests
```

There is nothing else to install. The tests take a few seconds. Node.js is only used for one example.

## Break a check

The best way to improve a check is to fool it.

1. Pick an intent: `claim-check show payments/refund-within-charge`
2. Think of a bug that makes its sentence false, but that the check might miss.
3. Add it to `bugs()` in that intent's `examples.py`.
4. Run `claim-check gate payments`

Not caught? You found a hole. Now choose:

- **Fix it too:** change `check.py` until the gate says it is caught. This is the most useful pull request we can get.
- **Just the bug:** move it to a function `missed()` in the same file, and say where you have seen it. The gate then passes and
  counts it as a bug that is known to slip through. Whoever fixes the check moves it to `bugs()`.

Caught? Then the check is a little more trustworthy, and the bug is still welcome if it is a new kind.

The opposite counts too: correct code that a check refuses belongs in `good()`.

## Review an intent

An intent becomes **reviewed** when two people put their name on it. Ask yourself:

- Is the sentence what people mean when they ask for this?
- Can code be wrong and still make the sentence true? Then `not_checked` should say so.
- Can code be fine and still fail?
- Are the planted bugs ones that people really make?

Then add your GitHub name to `reviewers` in a pull request, with a sentence about what you looked at. Reviewing something
you wrote yourself doesn't count.

## Add an intent or a pack

See [write an intent](docs/write-an-intent.md). For a new pack, open an issue first so nobody does double work.

## Change the framework

`claim_check/core.py` decides what counts as a pass, so changes there need a test in `tests/test_core.py` and two
people who agree, as soon as there are two maintainers. Please keep the project free of dependencies.

## Before you open a pull request

```bash
python -m unittest discover -s tests && claim-check gate && python projects/shop/plant_bugs.py --write && python tools/make_map.py
```

This also updates the files that are made by a program. After changing a picture's source, run `python tools/make_images.py`.

**Titles** of commits and pull requests are short and say what changed in the project: "Add PyPI publishing workflow", "Fix empty
sessions in own-data-only". Titles, descriptions, issues and docs hold no personal tasks, approvals or status notes for one person.

How merging works: [maintaining](docs/maintaining.md).
