# Outside tests: the method, written before the results

Written on 2026-12-29, before any claim was written or any score was seen. Changes after that are listed at the end, with
the reason. Seed for every random choice: **20261229**.

A lower score than before is a fine result. Nothing in claim-check is tuned on these tests.

## Test 1: AI code that looks done but is wrong

**Data.** [HumanEval+](https://github.com/evalplus/evalplus) has 164 small Python tasks, a right answer for each, and a much
bigger set of inputs than the original tests. Its authors also published the code that several AI models wrote for them.

**Who decides what is wrong.** HumanEval+ alone, never claim-check. Code *looks done* when it passes the original tests, and
is *really wrong* when it then fails the bigger set. Code that passes both is *right*.

**Which tasks.** Every task with at least one published answer that looks done but is wrong, and one that is right: 38 tasks
(answers with temperature 0, plus the first 20 of ChatGPT with temperature 0.8). For each task one wrong and one right answer
are drawn at random. All others are used for a second count.

**Three ways to check, same information.** Fresh AI sessions, which don't know the purpose or see any code, get only the text
of the task:

1. claim-check: write claims, only with intents that fit. "Nothing fits" is an allowed answer.
2. ordinary tests: write a normal test file.
3. plain AI review: another fresh session reads the text *and* the code (wrong and right ones, shuffled) and says right or wrong.

**Counted.** Wrong code caught, right code flagged (the drawn answer, and the official right answer), and tasks where nothing
fits. A claim that could not run is not a catch. A claim counts as a catch only if it fails on the wrong code and passes on
the official right answer. A flag on right code is a false alarm, whatever the reason.

## Test 2: the same claims in another language

**Data.** [QuixBugs](https://github.com/jkoppel/QuixBugs): 40 classic programs, each with one real bug, in Python **and** Java.
From the 31 with plain inputs and answers, 20 are drawn at random. A fresh AI session gets the description and the name, no
code. The claims are the same for both languages. Only the adapter differs.

**Counted.** As above, for each language, and whether both languages get the same verdict.

## Test 3: the 30 bugs again

The same 30 bugs from [BugsInPy](https://github.com/soarsmu/BugsInPy), claims and adapters as on 2026-12-25, not changed. Only
claim-check is newer. Run on the first commit and the newest one in the same environment, so that a difference comes from the
tool. Then each of the 15 fixed versions that were flagged gets one label, from reading the claim and the code:
*real problem in the code*, *mistake in the claim or adapter*, *old code on a newer Python or library*, or *open to
opinion*. A second session labels them without seeing the first labels. We report how often the two agree.

## Test 4: do two model families miss different bugs?

The question from [the study plan](../../docs/study-review-families.md), with data by others.
[Code Review Bench](https://github.com/withmartian/code-review-benchmark) has 50 real pull requests, 173 known problems, and
what each AI reviewer found, judged by six models.

**Reviewers** whose maker is known or plain from the name: Anthropic (`claude`, `claude-code`, `mra-claude`), OpenAI
(`mra-openai`), Google (`gemini`, `gemini-v2`). The `mra-` ones are one tool run with different models, and `mra-mix` is that
tool with a mix. The benchmark does not describe them, so their family comes from the name only. Other tools don't say which
models they use and are left out.

**Counted.** The problems in the benchmark's "core" group. A problem is found when at least half of the six judges say so.
For each pair of reviewers: problems missed by both, divided by what independent reviewers with the same catch rates would miss
together. Average for pairs within one family, and across families. Then *across ÷ within*, with a 95% range from resampling the
pull requests 10,000 times. The limits are those of the study plan: clearly below 0.5 keeps the two-family rule, clearly near 1
drops it, anything else is not enough to tell. Also: what `mra-mix` finds next to `mra-claude` and `mra-openai`.

## Ranges

95% Wilson ranges for a share. For differences between two ways to check the same tasks: exact McNemar.

## What changed after this was written

- **Test 2:** eight requests showed a solution, because our script copied the wrong part of the file. We made them again and a new session wrote
  new claims, before any of them was scored.
- **Test 2, Java:** our bridge stopped on numbers beyond 32 bits. It now passes them on, and Java refuses them. The three programs that this
  touched were run again.
- **Test 1:** some of the AI code fills the memory. Each run got a limit of 2 GB, and the scoring started again. A second full run gave the same result.
- **Test 3:** two programs had no answer at first: one needed a file that its build makes, the other got a package from claim-check's own
  environment. Both setups were fixed, and all 30 were run again.
- **Test 3, labels:** one person's reading turned out not to be independent, so two fresh AI sessions gave the labels.
- **Test 4:** nothing changed. Two other ways to compare (correlation of misses, and problems gained by the second reviewer) were added after the
  result. They say the same.
- Not planned, so read with care: the split of test 1 by kind of claim.

Data by others, with their licences: HumanEval and QuixBugs (MIT), HumanEval+ (Apache-2.0), Code Review Bench (MIT), BugsInPy (its projects have
their own). `blind.json` holds the requests of the first two.
