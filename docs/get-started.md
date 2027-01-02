# Get started

About ten minutes, most of it reading. You need Python 3.11 or newer. Your own code can be in any language.

## 1. Install

```bash
pip install https://github.com/yaitsmesj/claim-check/archive/refs/tags/v0.2.1.zip
```

There are no other packages to install. In a project that uses uv:

```bash
uv add --dev "claimchecks @ https://github.com/yaitsmesj/claim-check/archive/refs/tags/v0.2.1.zip"
```

`git+https://` also works with pip, but not with uv, which can't read this kind of git repository (sha256) yet. This
address keeps one version: [more on that](for-agents.md#install).

## 2. See it find a mistake

```bash
git clone https://github.com/yaitsmesj/claim-check && cd claim-check
```

```bash
claim-check run examples/python-cache/claims.toml
```

That one passes. If you have Node.js, try the one with a mistake in it:

```bash
claim-check run examples/node-payments/claims.toml
```

## 3. Start with something you asked an AI for

Say you asked for a cache. In your own project:

```bash
claim-check start cache --adapter python
```

This writes `claims.toml` and `my_adapter.py`. Both have places to fill in. With `--adapter node` you get a JavaScript
adapter. Two more ways to find what fits: `claim-check suggest "add a cache for prices"`, or
look at [the map](map.md).

## 4. Connect your code

The claims file talks about `set`, `get` and so on. A small file called an adapter says which of your functions those are:

```python
# my_adapter.py, filled in (two of its functions)
from my_project.cache import Cache

now = 0
cache = Cache(clock=lambda: now)      # a pretend clock, so nobody has to wait


def set(key, value, seconds): cache.set(key, value, ttl=seconds)
def get(key): return cache.get(key)
```

Your code is not Python? An adapter can be any program: [adapters](adapters.md).

An AI can write this file for you. **Do read it**: if the adapter calls the wrong code, the result means nothing.

## 5. Run it, and read all three parts

```bash
claim-check run claims.toml
```

1. **Passed or failed.** A failure shows an example, so you can try it yourself. After many random steps it shows only the
   last ones, and says so.
2. **Nobody checked these.** Known gaps. Test them another way, or [ask for a check](../../../issues/new/choose).
3. **These need a person to decide.** That is you.

Did something fail that you think is fine? Check the adapter first, then [tell us](../../../issues/new/choose). In our own
first tests, four of six failures were our mistake and not the code's.

## 6. Run it on every pull request

Save this as `.github/workflows/claims.yml`. The result appears in the summary of the run:

```yaml
name: claims
on: [pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with: { persist-credentials: false }
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      # install your project here
      - uses: yaitsmesj/claim-check@v0.2.1
        with: { file: claims.toml }
```

## 7. Let your AI use it too

[skills/claim-check/SKILL.md](../skills/claim-check/SKILL.md) tells a coding assistant how to choose claims, write the
adapter and report gaps honestly. In Claude Code 2.1.275 or newer, this adds it as a plugin:

```text
/plugin install claim-check --marketplace yaitsmesj/claim-check
```

In Codex, these two commands add it:

```bash
codex plugin marketplace add yaitsmesj/claim-check
codex plugin add claim-check@claim-check
```

The file [plugin.json](../plugin.json) describes the same plugin in Agent Plugins, a format that several assistants share.
For an assistant without plugins, copy the folder `skills/claim-check` to where it keeps its skills. For a whole team, put it in
the project: `.agents/skills/` works for several assistants, `.claude/skills/` for Claude Code. The skill still needs the
command from step 1.

**Next:** [walk through a payment mistake](walkthrough-payments.md), or [a whole shop](walkthrough-shop.md).
