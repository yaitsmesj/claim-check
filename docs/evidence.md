# What we measured

Small experiments. The first three used the 32 intents that existed while building version 0.1; there are 49 now. They guided the design. They don't prove that the idea works for you.

**In short:** on data by others, the claims notice some real bugs. For small functions that compute an answer they did much worse than ordinary tests, until a claim could list the expected answers. Now they do the same there, not better. Use them next to your tests, not instead.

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
code before and after the fix. We drew 30 at random; they came from 7 projects. For each one, an AI saw the code and the name of the feature, but
not the bug or the fix. It chose claims and wrote an adapter. We then ran them on both versions.

| | Of 30 |
|---|---|
| The claims noticed the bug | **12** |
| The fixed code was still flagged for something | **15** |
| Noticed the bug, and nothing flagged after the fix | 9 |

So most bugs were missed. An earlier try on 10 bugs that we picked caught 7, with 4 fixed versions flagged. Picked bugs flatter,
so use the 30.

**On 2026-12-30 we ran the same claims again** on the newest code (`d588afa`) and on the first version. All 30 results are the same.
The fixes since then were about other things.

**What the 15 flags are.** Two AI sessions looked at each flag without seeing each other's answer. They agreed on all 15. They
are the same model, so that is less than two opinions; we repeated 8 of the 9 real problems by hand.

| Why the fixed version was flagged | Of 15 |
|---|---|
| Another real problem in that code, such as `--retries 0`, which breaks the command | **9** |
| A mistake in the claim or the adapter | 4 |
| Old code on a newer Python | 1 |
| People could disagree | 1 |

So 4 to 6 of the 30 fixed versions (13% to 20%) got a false alarm, not 15.
*Limits: one AI, one try for each bug, only Python. [All labels with reasons](../experiments/outside/results/bugsinpy_flags.json).*

## Do they catch AI code that looks done but is wrong?

Rarely, for small functions that compute an answer, before one more intent was made because of this result: see the next part. [HumanEval+](https://github.com/evalplus/evalplus) has small tasks, many test
inputs, and code that AI models wrote. We took the 38 tasks where a published answer passes the original tests and is still wrong.
Fresh AI sessions saw only the request, never the code.

| Way to check | Wrong code noticed, of 38 | Right AI code flagged, of 38 |
|---|---|---|
| Claims, ready-made intents only | **6** (16%, range 7 to 30) | 1 |
| Ordinary tests, written by the same AI | **26** (68%, range 53 to 81) | 3 |
| The same AI reads the code | **31** (82%, range 67 to 91) | 2 |

The claims noticed nothing that the other two missed. The reason is a gap that we knew
([#19](https://github.com/yaitsmesj/claim-check/issues/19)): no intent says "for this input, the answer is that". For 12 tasks
nothing fitted, and for 14 the claims could only say "it gives an answer". Where a claim looked at the answer itself, 6 of 12 were
noticed. (That last split was made after seeing the results.)
*Limits: small, well-known tasks that the AI may have seen in training, one try for each, older AI models wrote the code.*

**What to take from it:** these tasks have no payments, sign-in or cache, where most intents are. We found no public set of such bugs, so for those there is no outside number yet.

## Did listing the expected answers close that gap?

Yes, on new tasks. `core/listed-results` says "for this input, the answer is that". It was made because of the result above, so those
38 tasks can't judge it. We took 40 others, drawn at random from [MBPP+](https://github.com/evalplus/mbppplus_release), with code that
13 AI models wrote. The [method](../experiments/outside/PROTOCOL-listed-results.md) was written first. The AI sessions that wrote the
claims saw only the request, and nobody told them that one intent was new.

| Way to check | Wrong code noticed, of 40 | Right AI code flagged, of 40 |
|---|---|---|
| Claims, now with `core/listed-results` | **23** (58%, range 42 to 71) | 3 |
| Ordinary tests, written by the same AI | **23** (58%, range 42 to 71) | 2 |

All 23 come from the new intent. 21 of them are the same tasks for both ways, so together they notice 25. Both missed the other 15.
We read those afterwards: most go wrong only where the request says nothing, such as lists of different lengths, or are too slow
for big inputs. The flags come from requests that leave something open, such as what an empty text gives.

**What to take from it:** a list of inputs and answers does what an ordinary test does, and is as good as the list. It has to come from the
request. If your project has tests already, this adds a second list, not a better kind of check.
*Limits: small, well-known tasks that the AI may have seen in training, one try for each. Older AI models wrote the code.*

## Does the same claim work in another language?

Yes, with care. [QuixBugs](https://github.com/jkoppel/QuixBugs) has the same small programs with the same bug in Python and in
Java. We drew 20, and used the same claims for both.

| | Python | Java |
|---|---|---|
| Bug noticed, of 20 | **14** (range 48% to 85%) | **11** (range 34% to 74%) |
| Right program flagged | 0 | 4 |

Two of the four flags in Java are numbers too big for a Java `int`: our inputs were wrong for that language. The other two are real:
QuixBugs' own corrected `shunting_yard` in Java gets `1 - 8 / 4 * 2` wrong, and its `wrap` never ends for some texts.
*Limits: well-known programs, and most of these bugs crash or never end, which is the easy kind. The AI had probably seen them.*

## Do two model families miss different problems?

We see no sign of it. [Code Review Bench](https://github.com/withmartian/code-review-benchmark) has 50 real pull requests and what
many AI reviewers said about them. We used 158 known problems and the six reviewers whose maker is clear.

- A second reviewer helps: together, two find about 15 more of every 100 problems than the better one alone.
- It doesn't matter much whose model it is: 14 more with the same maker, 15 more with another one. Problems missed by both, compared with
  what chance gives: 0.98 times as many across makers as within one (range 0.92 to 1.04).

By the limits in [our own plan](study-review-families.md), that speaks for asking for two *reviewers*, not two *families*. A study with more data
points the same way: three runs of one model found 68.0% and 53.6% of the bugs in its two tests, three different models 66.8% and 52.8%
([arXiv 2610.13668](https://arxiv.org/abs/2610.13668), table 3).
*Limits: six reviewers, and those of one maker are different tools, not two runs of the same one. For two of them the maker is known only
from the name. AI judges decided what counts as found.*

## Is the project itself looked after?

[OpenSSF Scorecard](https://github.com/ossf/scorecard) 5.7.0 gives **7.6 of 10** for the 11 checks that it can do on a copy of the code
(`d588afa`). Lowest: no fuzzing (0), no static analysis (0), security policy (3). It says nothing about whether the checks are good.

## Repeat it

The [method](../experiments/outside/PROTOCOL.md) was written and pushed before the first score. The one for new-check was written before its first score too, but pushed later. One command for each test downloads the public data and prints the table:

```bash
python experiments/outside/repeat.py ai-code     # or: new-check, languages, old-bugs, reviewers
```

It runs code by AI models and strangers, so use a computer or container that you can throw away.

## Not measured yet

- The packs for payments, sign-in, caches and uploads on real bugs by others. That is where the tool should be strongest.
- Claims written by people. All of the above were written by one AI.
- Whether people decide better with this report than with a normal review.
- Whether people read "passed" as more than it says.

The last two matter more than anything above. If you can help with one, please do.
