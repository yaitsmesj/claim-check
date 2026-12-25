# Write an intent

You will make one small folder. This example is real and lives in
[examples/own-pack](../examples/own-pack/claim_check_web_text). It checks slugs, the part of a web address made from a
title.

![First the gate refuses the word proper. After the sentence says what a slug may contain, it accepts it.](images/own-intent.svg)

## 1. Make the files

```bash
claim-check new my-pack
```

```bash
claim-check new my-pack slug-plain-characters
```

## 2. Write the sentence

In `intent.toml`:

```toml
sentence = "For each input in {inputs}, {target} returns a slug of one or more plain characters."
```

Say what a program can see: what goes in and what must come out. If you want to write "correct" or "handled", ask
"how would I notice?" and write that instead. Define new terms in `terms.toml`:

```toml
"plain characters" = "The letters a to z, the digits 0 to 9 and the hyphen."
```

Fill in `not_checked` honestly. It is the part people need most.

## 3. Write the check

```python
def check(ctx, target, inputs):
    for title in inputs:
        ctx.case()                                      # count what you try
        result = target.call(title)
        if not result.ok:                               # it ended with an error
            ctx.fail(f"title {short(title)} ended with {result.describe()}")
        if not isinstance(result.value, str) or not re.fullmatch(r"[a-z0-9-]+", result.value):
            ctx.fail(f"title {short(title)} gave {short(result.value)}")
```

- `ctx.fail(...)` when the sentence is false. Show the input, so someone can repeat it.
- `ctx.cannot_run(...)` when there is no answer, for example when a list is empty.
- No network, no clock and no unseeded randomness. No AI.

## 4. Plant bugs

In `examples.py`, give at least two correct pieces of code and three with a bug that people really make:

```python
def bugs():
    yield "only replaces spaces", {"target": lambda t: t.lower().replace(" ", "-"), **TITLES}
```

Make the two correct ones differ, so the check doesn't demand one particular way of writing the code.

## 5. Run the gate

```bash
claim-check --pack my-pack gate my-pack
```

It names every undefined word, every bug that wasn't caught and every correct example that was refused.
