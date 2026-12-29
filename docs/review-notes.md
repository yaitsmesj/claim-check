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
| `reviewer` | for `human` | The person, or the bot that ran the review. Each person counts as their own reviewer. |
| `saw` | yes | `all`, or the files with `,` between them. Patterns work: `src/`, `**/*.py`. |
| `verdict` | yes | `approve`, `changes` (asks for changes) or `comment`. |
| `commit` | in comments | The commit the review looked at, 7 to 64 letters `0-9a-f`. In a commit message it is that commit. |

Rules:

- A field may appear once. A value can't be empty and can't hold `;`.
- Any other field (`run=123`, `tool=my-bot`) is kept and shown, so the format can grow.
- A line that can't be read is listed as a problem. It never stops the report.
- `claim-check note` writes a correct line: `claim-check note --model gpt-6 --saw all --verdict approve`.

## Where notes go

**In a commit message, as a trailer.** These survive a squash merge, because GitHub puts the messages of all commits in
the squashed one. A note in a commit covers the change up to that commit. Files that change after it are listed as
*changed after the review*.

**In a pull request comment.** Write the same line, with `commit=`. Only comments by maintainers (owner, member,
collaborator) and bots count. Others are listed as *not counted*, so a stranger can't add reviews. Comments are lost
when the pull request is merged, so prefer trailers for anything you want to keep.

**In a file**, with `--notes notes.txt`. Every line that starts with `Review-Note:` counts.

## The score: gaps, not one number

`claim-check reviews --base origin/main` looks at three things:

- **Independence:** how many different reviewers looked. Families count, not versions: `claude-opus-5` and
  `claude-sonnet-5` are one. Each person is one.
- **Coverage:** which changed files each reviewer saw, and which changed after the review.
- **Risk:** files about sign-in, sessions, secrets, payments, permissions, migrations and workflows want 2 families.
  Docs want none. Everything else wants 1.

```
2 independent reviewers, 3 of 3 changed files seen, 1 gap

Gaps:
- src/auth.py is high risk and wants 2 families; seen by 1: anthropic.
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
paths = ["src/payments/**", "**/*auth*"]

[[risk]]
level = "low"
families = 0
paths = ["docs/**", "**/*.md"]

[otherwise]
level = "normal"
families = 1
```

`claim-check reviews --rules reviews.toml`. `*` stays inside one folder, `**/` is any number of folders, a trailing `/`
means everything in that folder. Matching ignores capital letters.

## What this does not tell you

- That a review happened, or was any good. A note is a claim.
- That the model named is the model that ran.
- That two families are really independent: they may learn from the same data. Whether two families catch more than one
  is a question for data, not for this tool ([issue 36](https://github.com/yaitsmesj/claim-check/issues/36)).
- That the risk rules fit your project. They are a guess by file name.
