# Does the new check close the gap? The method, written before the results

Written on 2026-12-29, after `core/listed-results` was finished and before any claim was written or any score was seen. Changes
after that are listed at the end, with the reason. Seed for every random choice: **20261230**.

**Why.** On 38 tasks of HumanEval+, claims noticed 6 wrong AI answers and ordinary tests 26. The new check was made because of
that result, so those 38 tasks can't judge it. This test uses tasks that played no part.

**Data.** [MBPP+](https://github.com/evalplus/mbppplus_release) v0.2.0: 378 small Python tasks by other people, with a right answer
and many more inputs than the original three tests. Its authors published the code that 13 AI models wrote for them (temperature 0).

**Left out before looking.** Tasks whose inputs need types that a file can't hold (evalplus converts them by hand), and the tasks for which evalplus
uses a rule of its own instead of "equal".

**Who decides what is wrong.** MBPP+ alone. *Looks done* passes the original tests and fails the bigger set. *Right* passes both.

**Which tasks.** From every task left with at least one published answer that looks done but is wrong and one that is right,
40 are drawn at random (all, if there are fewer). For each, one wrong and one right answer are drawn at random.

**Two ways to check, same information.** Fresh AI sessions, which don't know the purpose, don't see any code and aren't told that one
check is new, get only the text of the task:

1. claim-check: write claims, only with intents that fit. "Nothing fits" is an allowed answer.
2. ordinary tests: write a normal test file.

The plain AI review of the first round is not repeated, because it doesn't depend on the new check.

**Counted**, as in the first round: wrong code caught (it fails on the wrong code, for a reason that doesn't also fail the official right
answer), right code flagged (the drawn answer, and the official one), tasks where nothing fits. A claim that could not run is not a
catch. Also: how many catches come only from the new check. 95% Wilson ranges, and exact McNemar between the two ways.

**What would be a bad result.** If claims still catch far fewer than ordinary tests, or flag clearly more right code, we say so on the
evidence page. Nothing in the check is changed after the scores are seen, unless it is listed below with both numbers.

**A limit of both ways.** These tasks are public, so an AI may have met them before.

## What changed after this was written

- Before anything was drawn for use: some published answers are a whole chat message, or end in the middle of a line. They are cleaned like
  evalplus does it (keep the function and what it needs), and the draw is made after that.
- After that cleaning, 75 tasks could be used, and 40 were drawn.
- The two sessions that wrote claims each looked outside their own 20 folders once: one saw the other requests, the other saw one line of the
  other's claims after its own were finished. Neither saw any code. One session noticed that the tasks are from MBPP.
- After the scores were seen, only the wording of one message changed: where the listed result comes from. No verdict depends on it.
