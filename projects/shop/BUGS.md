# Mistakes planted in the shop

Made by `python projects/shop/plant_bugs.py --write`. Don't edit it by hand.

**27 of 29 noticed.** We chose these mistakes ourselves, so this is not a measure of how many real bugs the checks find.

| Mistake | Noticed by | What the report says |
|---|---|---|
| Capital letters in a password are ignored | `signin/basic-sign-in` | signin/only-own-password: ann could sign in with capital letters instead of the password (15 characters) |
| Signing out only answers politely | `signin/basic-sign-in` | signin/sign-out-ends-session: the session still works after signing out |
| A reset link works again and again | `signin/basic-sign-in` | signin/reset-code-works-once: the reset code worked a second time |
| Anyone who is signed in can read every note | `signin/own-data-only` | bo could read what ann saved: 'private text of ann' |
| Passwords are stored as a plain sha256 | `signin/password-not-stored` | the password of ann is in the stored data as its sha256 with nothing added |
| A new page was added and nobody protected it | `core/login-required` | /admin/export answers 200 without a login |
| Search finds products with any of the words | `core/filter-exact` | query 'blue mug' also returned {'name': 'Red mug'} |
| Search cares about capital letters | `core/filter-exact` | query 'mug' left out {'name': 'Mug, large and BLUE'} |
| Prices are sorted as text | `core/sorted-by` | 1000 came before 90 |
| Sorting changes the list of the shop | `core/input-unchanged` | input [{'price': 1000}, {'price': 900}] was changed to [{'price': 900}, {'price': 1000}] |
| Each page skips one product | `core/pages-complete` | item 5 is {'name': 'Mug 5', 'price': 12}, not {'name': 'Mug 4', 'price': 5} |
| The price cache is not emptied when a price changes | `cache/change-shows-up` | after 3 was written to a, reading a gave 1, not 3 |
| Prices stay in the cache for ever | `cache/basic-cache` | cache/value-expires: after 11 seconds a value with a lifetime of 10 was still there: 'stored' |
| An empty import file crashes the shop | `core/only-listed-errors` | input '' ended with IndexError: string index out of range |
| Trying a payment again charges twice | `payments/charge-and-refund` | payments/retry-charges-once: after a charge of 500 and one retry the total is 1000 |
| Part refunds add up to more than was paid | `payments/charge-and-refund` | payments/refund-within-charge: after a refund of 300 from 500, a refund of 201 was accepted |
| A negative amount is accepted | `payments/charge-and-refund` | payments/bad-amount-refused: a charge of 0 was accepted |
| A declined payment is hidden | `payments/charge-and-refund` | payments/declined-changes-nothing: a declined charge returned None instead of an error |
| Photos keep the name they came with | `uploads/same-name-kept-apart`<br>`uploads/name-stays-inside` | photo.jpg with b'first' came back different after another file with that name: 'c2Vjb25k' |
| The size limit is one byte off | `uploads/size-limit` | uploading 'largest.bin' with 2000 bytes was refused: ValueError: the photo is too large |
| A failed mail is only written in the log | `failures/dependency-outage` | failures/failure-is-reported: the dependency failed but the action returned None |
| The whole card number is in the log | `core/secret-not-in-output` | input 'SECRET 1234': the secret is in the printed or logged text, as it is |
| An unknown currency quietly becomes a dollar | `core/setting-defined` | core/setting-unknown-refused: SHOP_CURRENCY = 'euro' gave '$' instead of an error or '€' |
| The order form accepts 0 pieces | `core/listed-input-refused` | '0' was accepted and returned 0 |
| Someone who signs up with a name that is taken gets the account | `signin/taken-name-kept` | after a second sign-up with 'ann', signing in as ann with the first password was refused: Refused: wrong name or password |
| Reset codes are short enough to guess | `signin/reset-code-many-values` | reset codes of 6 characters allow about as many codes as there are numbers with 6 digits, not 15 |
| The session cookie can be read by scripts on the page | **nobody** | Nothing. Can you write a check? |
| The password form has no label for its field | `web/form-labels` | /login line 1: input has no label with text |
| The cost of guessing passwords is almost nothing | **nobody** | Nothing. Can you write a check? |
