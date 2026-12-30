# Walkthrough: a whole shop, and 29 ways to break it

One claim is easy. What about a request with many parts? [projects/shop](../projects/shop) is a small web shop made for
trying this out, with accounts, products, a price cache, payments, photos and mail.

## One request, 23 claims

[claims.toml](../projects/shop/claims.toml) splits the request into claims from seven packs. The
[adapter](../projects/shop/adapter.py) is about 150 lines and mostly one-line functions.

![23 claims passed, 7 things have no check, 3 are left to a person.](images/shop-pass.svg)

All green. But would it be red if something were wrong?

## Break it on purpose

[bugs.toml](../projects/shop/bugs.toml) lists 29 mistakes that people and AIs make. A script puts each one in a copy of the
shop and runs the claims again.

![26 of 29 mistakes were noticed and 3 were missed.](images/shop-bugs.svg)

**26 noticed, 3 missed.** [BUGS.md](../projects/shop/BUGS.md) shows which claim noticed each one, and what it said.

We chose these mistakes ourselves, and we know our own checks, so 26 of 29 is flattering. When a program made 80 small
random changes to the shop instead, the 21 claims of that time noticed 49. Some of the
other 31 change nothing that matters, but not all of them. [More about that](evidence.md).

## The three missed ones are yours

Each one is a check that nobody has written yet. To take one:

1. Write an intent that notices it: [how](write-an-intent.md).
2. Add a claim to the shop that uses it.
3. Remove `missed = true` from the mistake in `bugs.toml`.
4. Run `python projects/shop/plant_bugs.py --write`.

Or add a mistake you have seen in real life. If nobody notices it, that is a real contribution too.
