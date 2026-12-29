# Roadmap

The question behind everything here: how sure can you be about work that an AI built? Claim checks and multi-model
review are the first two tools for it.

Order, not dates. Tell us if the order is wrong.

**0.1, done: is the shape right?** Six packs, exact sentences, planted bugs, any language through adapters, and one
small shop to try everything on.

**0.2, now: is it useful?**
- Replay bugs that real projects had, before and after the fix
- First intents with two human reviewers
- The mistakes in the shop that nobody notices yet
- More small projects: bookings with time zones, a chat, a shared to-do list
- Packs written by people outside the project
- Ready-made adapters, so connecting common tools takes one line

**Review notes: who looked, and what they saw.** In 0.2: [review notes](review-notes.md), a comment on every pull request
and a badge. Next: signed notes, and numbers from real data on how much a second model family helps.
The goal is one report for a change an AI made: which claims hold, who reviewed what, and what nobody checked.

**0.3: is it easy?**
- The result as a comment on a pull request, not only in the summary of the run
- Better suggestions than word matching, still without AI
- Bigger intents that contain bigger intents

**Later: stronger than testing.** The same sentences checked by proof tools such as Lean or Dafny where that is
possible, so a claim can be marked "proven" rather than "tested".

**Not planned:** judging looks, wording or product choices, and using AI to decide whether something passed.
