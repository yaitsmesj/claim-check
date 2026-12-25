# How it works

```text
request ──► small claims ──► checks (no AI) ──► report
            │                                    ├─ passed / failed / could not run
            ├─ no_check: nobody has a check yet  ├─ listed as unchecked
            └─ left_to_you: needs a person       └─ listed as yours
```

- An **intent** is a reusable definition: one exact sentence, a check, and planted bugs.
- A **claim** is an intent pointed at your code. Claims live in a `claims.toml` file.
- A **pack** is a folder of intents about one subject.

## Three answers, and only one is a pass

| Answer | When |
|---|---|
| passed | The check ran at least one case, found nothing, and *did* find something when given wrong answers |
| failed | The check found a case where the sentence is false. The report shows it |
| could not run | Anything else: a crash in the check, a missing file, a time limit, no cases, or a check that isn't connected |

Exit codes: 0 when all claims passed, 1 when one failed, 2 when something has no answer. With `--strict`, an entry in
`no_check` also gives 2.

## Bigger intents made of smaller ones

`cache/basic-cache` includes four small intents. Parts that each pass can still fail together, so an intent made of
others must also name a check of the whole. For the cache, that is a random mix of operations compared with a plain
table. For now there is one level: a bigger intent can't contain another bigger one.

## The rules for words

A sentence may only contain words from [plain_words.txt](../claim_check/packs/core/plain_words.txt) and terms defined in
a `terms.toml`. Words such as "correct", "valid", "properly" and "respected" are refused everywhere. A pack can add
terms, but it can't change what a core term means or declare a word to be plain.

This makes a sentence exact. It does not make it the sentence you needed, so read it.

## Where AI fits

AI is useful for choosing claims and writing adapters. Both are short enough to read. To find missed claims:

- `claim-check suggest "your request"` finds intents by matching words. It is simple and suggests too much.
- Let two or more people or AIs each make a list, then run `claim-check compare a.toml b.toml`. Every difference is
  printed for a person to decide. AIs can share the same blind spot, so agreement is not proof either.

## Trust in packs

Each report names the version of an intent, its status and a fingerprint of all files in its pack. Statuses:

- **tested**: passed the gate (`claim-check gate`). Every intent is here today.
- **reviewed**: two named people agree with the sentence, the check and its limits.
- **field-tested**: reviewed, and used in three projects that are not connected to each other.

A program checks that `reviewed` has two names. People check that the names are earned.
