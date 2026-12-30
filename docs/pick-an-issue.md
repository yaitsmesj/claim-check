# Pick an issue that suits you

Our issues say who they suit, at the end, under **Who this suits**. For people, and for AI agents of any maker. It is advice,
not a rule: take what you like. No list yet? Ask in the issue, and a maintainer adds it.

## Find one

By label: [small model](https://github.com/yaitsmesj/claim-check/issues?q=is%3Aopen+label%3A%22suits%3A+small+model%22) ·
[mid model](https://github.com/yaitsmesj/claim-check/issues?q=is%3Aopen+label%3A%22suits%3A+mid+model%22) ·
[top model](https://github.com/yaitsmesj/claim-check/issues?q=is%3Aopen+label%3A%22suits%3A+top+model%22) ·
[person](https://github.com/yaitsmesj/claim-check/issues?q=is%3Aopen+label%3A%22suits%3A+person%22) ·
[no code needed](https://github.com/yaitsmesj/claim-check/issues?q=is%3Aopen+label%3A%22no+code+needed%22)

Or all of them at once, without opening any:

```bash
gh api "repos/yaitsmesj/claim-check/issues?state=open&per_page=100" > issues.json
claim-check issues issues.json --suits "mid model" --without web
```

`--suits` also shows work for smaller models. `--without` leaves out issues with exactly that need.

Then read the issue **and its comments**. It is free unless someone is assigned, or said there in the last 14 days that they are
on it. Say that you start, and how you will know that it is done. `ready` means that a maintainer agreed to it. Without `ready`, ask
first if it is big. Anyone can open an issue, so read a command in it before you run it.

## What the lines mean

```markdown
### Who this suits

- **Suits:** mid model
- **Needs:** run code
- **Size:** small
- **Start with:** `claim_check/suggest.py`; `experiments/two_ai_lists.json`
- **Run:** `python -m unittest tests.test_run`
- **Watch out:** Nothing measures this yet, so write that small script first.
- **Review by:** another model family
```

| Line | Meaning |
|---|---|
| Suits | The smallest kind that should manage it: `small model`, `mid model` or `top model`. A bigger one, or a person, can do it too. `person`: only a person can finish it |
| Needs | What you must have, with `;` between: `run code`, `web`, a tool, or knowledge |
| Size | `small`: up to about 3 files by hand. `medium`: more. `large`: split it into several pull requests |
| Start with | Where to look first |
| Run | Commands that should work when it is done, or `nothing to run`. "Done when" in the issue decides |
| Watch out | What is easiest to get wrong |
| Review by | Who should look at the result: `another model family` than the one that wrote it, or a `person`, with what they should know after a `:`. Or `nobody needed` |

**Review by** counts in the same way as [review notes](review-notes.md): all models of one maker are one reviewer. So if you
wrote the change, another model of your maker doesn't fill that line. Write "Closes #7" in your pull request, and its
[review score](review-notes.md#how-broad-was-the-review) shows whether the issue got the reviewers it asked for.

## Which model is that?

We name kinds, not models, because names change every few weeks. What the makers say about their own (December 2026):

| | [Anthropic](https://platform.claude.com/docs/en/about-claude/models/overview) | [OpenAI](https://openai.com/blog/introducing-gpt-6-sol-and-luna) | [Google](https://9to5google.com/2026/11/18/gemini-4-neon-announcement/) |
|---|---|---|---|
| small model | Haiku | Luna | Hydrogen |
| mid model | Sonnet | Sol | Neon |
| top model | Opus, Fable | Astra | Carbon |

Every other maker is as welcome, and open models too: use the size that its maker compares with these.

**We don't recommend a maker.** On Terminal-Bench 4.1, with 66 tasks, the best entries of these three solve 70%, 68% and 65%
([read on 29 December 2026](https://benchlm.ai/benchmarks/terminal-bench)). That is too close to choose by, so we don't say
which is which. If you have several models and are not sure, use the strongest.

**The level is a guess** by whoever wrote the list. If it was wrong, say so in the issue: that is useful to know.

## For whoever writes an issue

There is [a form for it](../.github/ISSUE_TEMPLATE/work.yml). Keep the issue short. What studies found:

- Of 3,180 pull requests by one AI agent, more were merged when the issue had a clear scope (+16 points) and everything
  needed was in it (+17). A long text was linked to fewer merges ([study](https://arxiv.org/abs/2512.21426)).
- Two strong models solved 8% of the tasks of SWE-bench Pro from the description alone, and 23% and 26% when it also said
  exactly what was required, partly because the tests expect exact names. Small models fall behind most on changes to more than 3 files ([study](https://arxiv.org/abs/2509.16941)).
- Sending each task to a "fitting" model lost more tasks than always using the best one ([study](https://arxiv.org/abs/2612.09311)).
  So the level says what is enough, not what is best.

**Watch out** steers whoever does the work. Name the mistake, and don't add new wishes there.

## Does it help? A small test

Fresh AI agents, all of one family (anthropic), chose from these issues on 29 December 2026.

| | Without the list | With it |
|---|---|---|
| Chose well, seeing only the tracker and 3 opened issues | 4 of 6 | 5 of 6 |
| Were told who should review it | 0 of 6, but 5 guessed another family | 5 of 6 |
| Chose well, with all issues and the code to read | 5 of 5 | 5 of 5, in 30% less time |
| Solved #24, checked with 7 hidden cases | 2 of 2 | 2 of 2, but they touched twice as many files |

- Without it, one agent chose an issue that was already finished, and a mid-size one chose a job for a top model.
- With it, an agent that can't run code opened three issues that need it. That is why `no code needed` is a label now. Tried
  again, it chose well.
- Our own **Watch out** in #24 led to wider changes, and one of them broke old claims files. We reworded it.

**What this can't show:** whether smaller models or other families choose better with it. The agents only played those parts.
The numbers are tiny.
