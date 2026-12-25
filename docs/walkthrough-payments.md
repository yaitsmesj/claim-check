# Walkthrough: a refund that pays out too much

Imagine you asked an AI: *"Build a payment system with refunds."* This could be part of the answer. (We wrote it, with one
mistake in it.)

![The refund function in shop.js. It compares each refund with the full payment.](images/payments-code.svg)

It looks fine. It even refuses a refund that is larger than the payment.

## What did we really ask for?

"Refunds" hides several promises. The `payments` pack writes them down, one by one:

| Promise | Exact meaning |
|---|---|
| `retry-charges-once` | Trying the same charge again changes nothing |
| `refund-within-charge` | All refunds together never add up to more than the charges |
| `bad-amount-refused` | 0, negative amounts and parts of a cent end with an error |
| `declined-changes-nothing` | If the provider says no, nothing changes |
| `ledger-matches` | After many random charges and refunds, the total equals a separate list |

(Shortened. `claim-check show payments/refund-within-charge` prints the exact sentence and what each word means.)

## Connect and run

[adapter.js](../examples/node-payments/adapter.js) connects the shop to those names, with a pretend payment provider.
[claims.toml](../examples/node-payments/claims.toml) says which claims to check.

![The report. After a refund of 300 from 500, a refund of 201 was accepted.](images/payments-fail.svg)

Pay 500, take back 300, take back 201: the shop pays out 501. Each refund was compared with the *whole* payment, and not
with what was left. Nobody had to read the code to find it, and you can repeat it by hand.

## Fix it and run again

The fix keeps count of what was already refunded.

![The same report after the fix: 1 passed, with 2 things nobody checked and 1 left to a person.](images/payments-pass.svg)

Look at the end of the report. It still says what it does **not** know: two charges at the same moment, messages from the
provider, and who may refund. A green result with an honest list is worth more than a green result alone.

*The pictures show real output of these commands, without the lines that name the full sentence and the files.*

**Next:** [a whole shop, and 29 ways to break it](walkthrough-shop.md)
