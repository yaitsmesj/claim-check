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
| expected if independent | (missed by A) × (missed by B) ÷ bugs. If *missed by both* is much higher, the two are not independent. |

Reviewers: three runs of one model, two models of one maker, and one model each from at least three makers. Same prompt,
same order of changes, temperature as the maker sets it.

**Where the bugs come from**, easiest first:

1. The 29 planted mistakes of the [shop](../projects/shop/BUGS.md).
2. Bugs from real projects with the fix, such as SWE-bench Verified or Defects4J, shown as the change that *added* the
   bug. These are harder: the change is bigger, and the bug was missed once already.
3. Bugs hidden in a bigger change, mixed with changes that are fine.

**What would change the defaults:** if *missed by both* across families is at most half of what it is within one
family, keep "2 families" for high-risk files. If it is about the same, say "2 reviewers" and drop the family rule.

## Study 2: look back

In public repositories with AI review notes or AI co-author lines, do changes that more families reviewed get reverted
or fixed less often in the next 90 days?

Things that can fool this, and what we do about them:

| Can fool it | What we do |
|---|---|
| Big, careful projects review more *and* have fewer bugs | Compare changes inside the same project |
| Hard changes get more reviews | Compare changes of similar size and the same kind of file |
| A fix doesn't always say what it fixes | Count reverts, and changes to the same lines within 90 days, not only "fix" in the title |
| AI review is new, so there is little history | Report the count of changes with each range, and say when it is too small |
| Notes can be faked | Only notes from CI bots, or signed ones once [#38](https://github.com/yaitsmesj/claim-check/issues/38) exists |

Result: a range, not one number, such as "changes with 2+ families were fixed later 10% to 30% less often (n = 400)".

## First result: a free pilot, 2026-12-29

15 one-line changes to the shop: 12 planted mistakes and 3 that are fine. Three separate runs of one model (family
anthropic) reviewed each change on its own.

| Reviewer | Caught | False alarms |
|---|---|---|
| A | 12 of 12 | 0 of 3 |
| B | 12 of 12 | 0 of 3 |
| C | 12 of 12 | 0 of 3 |

**What it means:** one-line planted mistakes, seen one at a time, are too easy for review. Every reviewer caught all of
them, so nothing can be learned about which bugs two reviewers both miss. The claims notice 25 of the 29 too. The
real study needs bugs of kind 2 and 3 above, and the 4 mistakes that no claim notices yet are a good next try.

Data: [pilot-2026-12-29.json](../experiments/review_families/pilot-2026-12-29.json). To make the same changes:
`python experiments/review_families/make_pilot.py OUT_FOLDER`.

## What it costs

| Part | Cost | Who |
|---|---|---|
| Within one family, shop and real bugs | free here | done in part |
| Other families: 3 makers × about 300 changes | about $15 to $40 in API calls, depending on models | needs the owner's yes and API keys |
| Look back over public repositories | free, but slow because of GitHub's rate limits | anyone |

## What this will not tell you

- Whether a review was any good beyond these bugs: style, design and what nobody wrote down are not counted.
- Anything about people reviewing. Only models are measured here.
- Results for other prompts or other kinds of code. We will publish the prompt with the numbers.
