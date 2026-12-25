---
name: claim-check
description: Check finished code against what the user asked for, using small exact claims and ordinary programs instead of your own opinion. Use after building or changing something common, such as a login, payments, a cache, uploads, retries, settings, search, sorting, paging or export, or when the user asks "did you really do it?" or "how do I know this works?".
---

# claim-check

You wrote the code, so your opinion that it works is weak evidence. Let a program decide what a program can decide, and say
plainly what is left.

## Steps

1. **Find the tool.** Run `claim-check --version`. If it is missing, ask the user before you install it:
   `pip install git+https://github.com/yaitsmesj/claim-check` (Python 3.11 or newer, no other packages).
2. **List the promises** in the user's request in your own words first. Include the ones they would be upset to miss.
3. **Match them.** Use `claim-check list`, `claim-check suggest "<request>"` and `claim-check show <intent>`. Read the exact
   sentence. Use an intent only if its sentence is what the user meant.
4. **Write `claims.toml`.** `claim-check start <pack or intent>` gives a start.
   - A promise with no fitting intent goes in `no_check`. Never leave it out, and never bend an intent to cover it.
   - Looks, wording and product choices go in `left_to_you`.
5. **Write a small adapter** that calls the user's real code. Do not copy logic into it, and do not catch errors in it.
   Replace only the outside world: the clock, the payment provider, the mail service.
6. **Run** `claim-check run claims.toml`.
7. **If something fails,** find out whether the code or the adapter is wrong, and say which. Fix the code. Never change the
   claim, the inputs or the adapter just to get a pass.
8. **Report** in this order: what failed or could not run, what nobody checked, what the user has to decide, what passed.

## Words to use

- A pass means "tested on these inputs", never "proven", "correct" or "secure".
- "Could not run" is not a pass.
- Ask the user to read the claims and the adapter. They are short, and everything rests on them.

Running claims runs code. Use a test copy with pretend services, and never real accounts, real money or production data.
