# What we measured

Small experiments, done while building version 0.1. The first three used the 32 intents that existed then; there are 48 now. They guided the design. They don't prove that the idea works for you.

## Do requests repeat?

An AI split 100 random public GitHub issues into 182 stated intents. The 20 most common patterns covered 53%. On 40 more
issues the same list covered 43%. Without patterns that were too vague to be a check, it was 34% and 20%.
*Limits: one AI, from the text of the issues only. "Covered" meant that a check seemed possible.*

## Do two AIs choose the same claims?

Two AI models from the same company each chose from this library for 20 of those issues, without seeing each other's
answer. For 14 of 20 they chose exactly the same intents. Of all intents that either chose, both chose 24 of 31 (77%),
counting bigger intents as their parts.

They also listed what the library **can't** check: 63 and 32 behaviours. So today it covers about 28% to 46% of what a
program could decide for these requests, and even that range shows how much the splitting differs. Lists:
[two_ai_lists.json](../experiments/two_ai_lists.json), [the instructions](../experiments/two_ai_task.md).

## Does `suggest` find them?

Word matching found 23 of those 31, but it suggested 123 to do so. It is a reminder, not an answer.

## Does one check fit different projects?

We pointed 38 claims at 25 published libraries, 22 for Python (some part of Python itself) and 3 for JavaScript, without
changing any check for a single library. 36 passed and 2 failed:

- **configparser** (Python) loses spaces and tabs at the start of a second line in a value.
- **tenacity** ends with its own `RetryError` unless you ask for the original error. That is documented, but it surprises
  code that only expects a `ConnectionError`.

The first run gave four more failures, and **all four were our fault**. Three came from our inputs: JavaScript has no
difference between 1 and 1.0. One came from an adapter whose fake clock wasn't connected. We fixed the inputs and the
adapter. Expect to check a failure before you believe it.
[Code](../experiments/libraries/run.py), [results](../experiments/libraries/results.txt).

## Do the claims notice mistakes in a whole project?

We chose 29 mistakes for the [shop](../projects/shop). Its 21 claims noticed 24; a 22nd claim, added later, makes that 25. We
wrote the shop, the mistakes and the checks, so that number is flattering.

Then a program made 80 random small changes to the code of the shop, one at a time, such as `<` to `<=` or 4 to 5. The
claims noticed **49 of 80**. Some of the other 31 change nothing that was promised, such as the wording of a page or the
length of a random code. Others are real gaps: nothing checks the sign-in form, for example. We have not sorted all 31.
Repeat it with `python experiments/mutate.py shop 80` (about two minutes).

## Do they catch bugs that real projects had?

Some. [BugsInPy](https://github.com/soarsmu/BugsInPy) is a public collection of real bugs in Python projects, each with the
code before and after the fix. We drew 30 at random. For each one, an AI saw the code and the name of the feature, but
not the bug or the fix. It chose claims and wrote an adapter. We then ran them on both versions.

| | Of 30 |
|---|---|
| The claims noticed the bug | **12** |
| The fixed code was still flagged for something | **15** |
| Noticed the bug, and nothing flagged after the fix | 9 |

So most bugs were missed, and half of the fixed versions still raised an alarm. Some of those alarms are the claim asking for more
than the project promises. We have not sorted all 15. An earlier try on 10 bugs that we picked caught 7, with 4 fixed versions
flagged. Picked bugs flatter, so use the 30.

Crashes and wrong refusals were noticed more often than wrong values, because few of our checks know the right value.
*Limits: one AI, one try for each bug, only Python, December 2026.*

## Not measured yet

- Whether people decide better with this report than with a normal review.
- Whether people read "passed" as more than it says.

These matter more than anything above. If you can help with one, please do.
