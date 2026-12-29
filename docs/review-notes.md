# Review notes: who looked at a change, and what they saw

More and more changes are reviewed by an AI before a person sees them. Two reviews by one model, or by two versions of
it, tend to miss the same things. A *review note* says which model family reviewed a change, which files it saw and
what it said. `claim-check reviews` reads the notes and shows the gaps.

```
Review-Note: family=anthropic; model=claude-opus-5; saw=all; verdict=approve
Review-Note: family=openai; model=gpt-6; saw=src/auth.py,src/login.py; verdict=changes
Review-Note: family=human; reviewer=ann; saw=all; verdict=approve
```

Nothing here asks an AI anything. **A note is a claim by whoever wrote it.** The report says where each note came from,
and nothing checks that the review really happened. Signing notes is planned
([issue 38](https://github.com/yaitsmesj/claim-check/issues/38)).

## The format

One line. It starts with `Review-Note:` (any capital letters), then `field=value` pairs with `;` between them.

| Field | Needed | Meaning |
|---|---|---|
| `family` | yes, unless `model` is a name we know | Who made the model, in small letters: `anthropic`, `openai`, `google`, `meta`, ... For a person: `human`. |
| `model` | no | The model's name. If we know who makes it, it must match `family`: `family=openai; model=claude-x` is refused. |
| `reviewer` | for `human` | The person, or the bot that ran the review, in small letters. Each person counts as their own reviewer. |
| `saw` | yes | `all`, or the files with `,` between them. Patterns work: `src/`, `**/*.py`. A file can't be called `all`. |
| `verdict` | yes | `approve`, `changes` (asks for changes) or `comment`. |
| `commit` | in comments | The commit the review looked at, 7 to 64 letters `0-9a-f`. In a commit message, without `commit=`, it is that commit. |

Rules:

- A field may appear once. A value can't be empty and can't hold `;`.
- Any other field (`run=123`, `tool=my-bot`) is kept and shown, so the format can grow. Unknown fields never change
  the score. `v=` and `sig=` are kept for later versions of this format.
- A family we don't know still counts, and the report asks you to check its spelling: `open-ai` and `openai` would be two.
- A line that can't be read is listed as a problem. It never stops the report.
- `claim-check note` writes a correct line: `claim-check note --model gpt-6 --saw all --verdict approve`.

## Where notes go

**In a commit message, as a trailer.** These survive a squash merge, because GitHub puts the messages of all commits in
the squashed one. A note in a commit covers the change up to that commit. Files that change after it are listed as
*changed after the review*, and are a gap when that leaves them short of reviewers. After a squash merge, every note in it belongs to the one squashed commit, so on `main` it
looks as fresh as the merge.

Whoever writes a commit writes its notes. In a pull request from a fork, that is a stranger, so use `--no-trailers`
there: the notes are shown and not counted.

**In a pull request comment.** Write the same line, with `commit=`. Only comments by maintainers (owner, member,
collaborator) and by `github-actions[bot]` count. Name other bots with `--bots`, but only ones that a stranger can't talk to:
many bots repeat what they are asked to. Others are listed as *not counted*. Comments are lost when the pull request is merged, so
prefer trailers for anything you want to keep. Get every comment, not only the first 30:

```bash
gh api --paginate --slurp repos/OWNER/REPO/issues/N/comments > comments.json
claim-check reviews --comments comments.json
```

**In a file**, with `--notes notes.txt`. Every line that starts with `Review-Note:` counts. Without `commit=`, a note
in a file is about the last commit.

When one reviewer left several notes, the newest decides: the one about the latest commit.

## The score: gaps, not one number

`claim-check reviews --base origin/main` looks at three things:

- **Independence:** how many independent reviewers looked. Families count, not versions: `claude-opus-5` and
  `claude-sonnet-5` are one reviewer. Each person is one.
- **Coverage:** which changed files each reviewer saw, and which changed after the review.
- **Risk**, by the first rule that fits a file:
  1. Workflows, lock files, requirements, Dockerfiles and migrations want 2.
  2. Other files in `docs/`, and `.md` files, want none.
  3. Files about sign-in, sessions, tokens, secrets, payments, permissions or admin want 2. A word counts only as a
     whole word of the path: `src/auth/api.py`, `authService.ts` and `OAuth2Client.java` fit; `author.py` and
     `tokenizer.py` don't.
  4. Everything else wants 1.

```
2 independent reviewers, 3 of 3 changed files seen, 1 gap

Gaps:
- src/auth.py is high risk and wants 2 independent reviewers; seen by 1: anthropic.
```

It also lists a reviewer whose last note asked for changes.

Exit code: 0, or 1 with `--strict` when there is a gap. 2 when something can't be read, such as a ref git doesn't know.
Output: `--format text`, `markdown` (for a pull request comment), `json`, or `badge` (a
[shields.io endpoint](https://shields.io/badges/endpoint-badge)).

### Your own risk rules

```toml
# reviews.toml. The first rule whose paths match a file decides.
[[risk]]
level = "high"
families = 3
paths = ["src/payments/**"]
words = ["auth", "login"]

[[risk]]
level = "low"
families = 0
paths = ["docs/**", "**/*.md"]

[otherwise]
level = "normal"
families = 1
```

`claim-check reviews --rules reviews.toml`. `families` is how many independent reviewers a file wants. `words` matches
whole words of the path. In `paths`, `*` stays inside one folder, `**/` is any number of folders, a trailing `/`
means everything in that folder. Matching ignores capital letters.

## On every pull request

```yaml
on: pull_request
jobs:
  reviews:
    runs-on: ubuntu-latest
    permissions: { contents: read, pull-requests: write }
    steps:
      - uses: actions/checkout@v7
        with: { fetch-depth: 0, persist-credentials: false }
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - uses: yaitsmesj/claim-check@main  # pin a release or commit in real use
        with: { file: "", reviews: "true" }
```

The result goes in the summary of the run, and in one comment on the pull request that is changed on each push. In a
pull request from a fork, notes in commit messages are shown and not counted, and there is no comment, because the
token can't write. `review-strict: "true"` fails the job on a gap. `review-rules: reviews.toml` uses your own rules, as
they are on the branch the pull request goes into, so a pull request can't loosen the rules for itself. `review-bots` names the
bots whose comments count.

This job can write comments, so don't run the code of a pull request in it: check your claims in
[a job of their own](get-started.md#6-run-it-on-every-pull-request). Use `pull_request`, not `pull_request_target`.

## Across many changes, and a badge

```bash
claim-check reviews --each --base v0.1.0 --head main
```

gives one row for each commit on `main`, so one for each squashed pull request: who reviewed it and how many gaps it has.
`--last 30` keeps the newest 30. With `--format badge` it is a [shields.io endpoint](https://shields.io/badges/endpoint-badge),
such as *AI reviews: 12 of 30 changes by 2+*. On `main`, every note in a squashed commit counts, also notes that came
from a fork, so read the squash message before you merge. This repository puts its own on a branch called `badges` after each merge
([the workflow](../.github/workflows/reviews-badge.yml)).

## What this does not tell you

- That a review happened, or was any good. A note is a claim.
- That the model named is the model that ran.
- That two families are really independent: they may learn from the same data. Whether two families catch more than one
  is a question for data, not for this tool ([issue 36](https://github.com/yaitsmesj/claim-check/issues/36)).
- That the risk rules fit your project. They are a guess by file name.
