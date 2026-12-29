# Does claim-check check itself?

Partly. `claim-check run self/claims.toml` checks twelve claims about its own code, such as "no claims file, however odd,
crashes the reader" and "no review note, however odd, crashes the reader". It runs on every change, and it has already found a bug: `suggest` didn't see that "sign-in" and
"sign in" are the same words.

But a judge can't prove it is honest by judging itself. If the core called every failure a pass, the self-check would
pass too. So there are three safety nets, and we measured each by planting small bugs in claim-check itself:

| Safety net | Bugs noticed in `core.py` (all 53 places) | In the other files (random 60 of 458 places) |
|---|---|---|
| Checking itself | 19 | 10 |
| The library gate (125 planted bugs at the time) | 31 | 21 |
| Plain tests that don't use claim-check to judge | 48 | 41 |
| At least one | 48 | 41 |

So the self-check is a useful example and a real test, but not the reason to trust the result. That has to come from the
plain tests and from people reading [core.py](../claim_check/core.py), which is kept to about 100 lines for that purpose.

Of the 5 that nobody noticed in `core.py`, we then added tests for two. The other three appear to change nothing, for
example returning `None` where `False` was returned. The 19 unnoticed ones in the other files are open work.

Repeat it with `python experiments/mutate.py` (about three minutes on four processors).
