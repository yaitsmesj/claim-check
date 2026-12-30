# Does a second model family catch more? A plan

`claim-check reviews` says that sign-in code wants two independent reviewers. That is a rule we chose. Before anyone
leans on it, we want numbers from real data, with honest ranges. This page is the plan, and the first small result.
Issue: [#36](https://github.com/yaitsmesj/claim-check/issues/36).

## The question

When two AI reviewers from **different** makers look at a change, do they miss **different** bugs? If two families
almost never miss the same bug, two families are worth much more than two runs of one. If they miss the same ones, a
second family adds little, and the rule should say so.

## Study 1: controlled

Take changes with a known bug, and changes that are fine. Give each one to reviewers one at a time, with the code around
it and a neutral message ("small cleanup"). Count, for each pair of reviewers:

| Number | Meaning |
|---|---|
| caught | bugs each reviewer found |
| false alarms | fine changes called a bug |
| missed by both | bugs that both missed. This is the number that matters. |
| expected if independent | (missed by A) × (missed by B) ÷ bugs. Some bugs are harder than others, so even independent reviewers miss together more often than this. It is a floor, not the test. |

The test is the comparison: *missed by both* for two runs of one family, against two families, with ranges from
resampling the bugs. Reviewers: three runs of one model, and one model each from at least three makers. Same prompt,
same order, the same temperature written down for each. Every prompt, model name and raw answer is saved. A bug counts as
caught only when the answer names the right problem, not only "bug".

**Where the bugs come from**, easiest first:

1. The 29 planted mistakes of the [shop](../projects/shop/BUGS.md).
2. Bugs from real projects, such as SWE-bench Verified or Defects4J, shown as the fix in reverse. Better: the commit that
   really added the bug (found with the SZZ method), which people missed once already.
3. Bugs hidden in a bigger change, mixed with changes that are fine.

Things that can fool it:

| Can fool it | What we do |
|---|---|
| Models learned these bugs and fixes in training | Prefer bugs from after each model's cutoff, and new planted ones |
| The answers are in this repository (BUGS.md) | Reviewers see only the code and the change |
| A weaker family misses more, so "both missed" goes up for the wrong reason | Compare pairs whose reviewers catch about as many bugs alone |
| A second family adds false alarms | Count them for each pair, next to the bugs it adds |

**What would change the defaults**, decided before the data comes in. Across families, *missed by both* divided by the
same number within one family:

- clearly below 0.5 (the whole range): keep "2 families" for high-risk files;
- clearly near 1: say "2 reviewers" and drop the family rule;
- in between, or too few bugs to tell: keep the rule, call it a guess in the docs, and get more bugs.

## Study 2: look back

In public repositories with AI review notes or AI co-author lines, do changes that more families reviewed get reverted
or fixed less often in the next 90 days?

Things that can fool this, and what we do about them:

| Can fool it | What we do |
|---|---|
| Big, careful projects review more *and* have fewer bugs | Compare changes inside the same project |
| Hard changes get more reviews | Compare changes of similar size and the same kind of file |
| A fix doesn't always say what it fixes | Count reverts, and changes to the same lines within 90 days, not only "fix" in the title |
| Busy projects change the same lines more often anyway | Compare with how often each project changes recent lines |
| More review catches bugs before the merge, so fewer show up later | That is the effect we want, but say that later fixes miss what was caught before |
| Projects that stop or move away drop out | Count only projects that are still active 90 days later, and say how many dropped |
| AI review is new, so there is little history | Report the count of changes with each range, and say when it is too small |
| Notes can be faked | Only notes from CI bots, or signed ones once [#38](https://github.com/yaitsmesj/claim-check/issues/38) exists |

Result: a range, not one number. A made-up example of the form: "changes with 2+ families were fixed later 10% to 30%
less often (n = 400)".

## First result: a free pilot, 2026-12-29

15 one-line changes to the shop: 12 planted mistakes and 3 that are fine. Three separate runs of one model (family
anthropic) reviewed each change on its own.

| Reviewer | Caught | False alarms |
|---|---|---|
| A | 12 of 12 | 0 of 3 |
| B | 12 of 12 | 0 of 3 |
| C | 12 of 12 | 0 of 3 |

A bug counted as caught when the answer named it. Two of the three fine changes were only a comment or type hints,
which is too easy too. The prompt and the raw answers were not kept, so this pilot can't be audited: the next run keeps
them.

**What it means:** one-line planted mistakes, seen one at a time, are too easy for review. Every reviewer caught all of
them, so nothing can be learned about which bugs two reviewers both miss. The claims of that time noticed 25 of the 29 too. The
real study needs bugs of kind 2 and 3 above, and the mistakes that no claim notices yet are a good next try.

Data: [pilot-2026-12-29.json](../experiments/review_families/pilot-2026-12-29.json). To make the same changes:
`python experiments/review_families/make_pilot.py OUT_FOLDER`.

## A look at data by others, 2026-12-30

In a public benchmark, reviewers of different makers did not miss more *different* problems than reviewers of the same maker: 0.98 times, range 0.92 to
1.04. By the limits above that is "clearly near 1". It is not the controlled study: the reviewers are different tools, not runs of one
prompt. [Numbers and limits](evidence.md#do-two-model-families-miss-different-problems).

## What it costs

| Part | Cost | Who |
|---|---|---|
| Within one family, shop and real bugs | free here | done in part |
| Other families: 3 makers × 1 run × about 300 changes, 5k to 20k tokens each | about $20 to $100 with small models, up to about $300 with the largest | needs the owner's yes and API keys |
| Look back over public repositories | free, but slow because of GitHub's rate limits | anyone |

## What this will not tell you

- Whether a review was any good beyond these bugs: style, design and what nobody wrote down are not counted.
- Anything about people reviewing. Only models are measured here.
- Results for other prompts or other kinds of code. We will publish the prompt with the numbers.
