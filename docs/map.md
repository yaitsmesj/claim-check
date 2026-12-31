# The map: from what people ask to what gets checked

Made by `python tools/make_map.py` from the packs. Don't edit it by hand.

51 intents in 7 packs. **In use** links to a claims file you can copy from. A gap is a check that nobody has written yet, so it is also an invitation.

## signin

Checks for accounts, passwords and sessions. Use a test copy, never real accounts.

People ask for: login, sign in, sign up, accounts, password, authentication, sessions

| Intent | What it checks | In use |
|---|---|---|
| `signin/basic-sign-in` | {sign_up}, {sign_in}, {who}, {sign_out}, {send_code} and {use_code} give the results in the table: {sign_in} accepts only the password, a session ends with one {sign_out}, and a reset code can be used once. **Made of:** only-own-password, sign-out-ends-session, reset-code-works-once, accounts-match-table. | [shop](../projects/shop/claims.toml) |
| `signin/own-data-only` | A text that {save} put under a session from {sign_in} is given back by {read} for its owner, and is refused for another user and for a visitor. | [shop](../projects/shop/claims.toml) |
| `signin/password-not-stored` | After {sign_up}, the password, its base64 and its direct hash appear nowhere in the stored data that {stored} returns. | [shop](../projects/shop/claims.toml) |
| `signin/session-cookie-flags` | Each session cookie that {site} returns after the sign-in form has every attribute in {attributes}. | [shop](../projects/shop/claims.toml) |
| `signin/taken-name-kept` | After a second {sign_up} with a taken name or another spelling of it, and another password, {sign_in} with the taken name accepts the first password and not the second, {who} never returns the taken name for a session from the second password, and {sign_in} with the second password and a spelling in {same_name} is refused. | [shop](../projects/shop/claims.toml) |
| `signin/accounts-match-table` (part) | For {count} random operations on {sign_in}, {sign_out}, {send_code} and {use_code}, {sign_in} and {who} return at each step what the table says. |  |
| `signin/only-own-password` (part) | For each user, {sign_in} with the name and password returns a session for which {who} returns that name, and {sign_in} with each other password or an unknown name is refused. |  |
| `signin/reset-code-works-once` (part) | After {use_code} with a reset code from {send_code} and a new password, {sign_in} accepts only the new password, a second {use_code} with that reset code is refused, and the password of another user is the same as before. |  |
| `signin/sign-out-ends-session` (part) | After {sign_out} with a session from {sign_in}, {who} is refused for that session and still returns the name for the session of another user. |  |

Gaps:

- Many guesses in a short time.
- How long a session or a reset code lasts.
- Whether an answer reveals that an account exists.
- Requests made by other websites, apart from the SameSite setting of the session cookie.
- Signing in through another company.

## payments

Checks for code that charges and refunds. Use a test copy with a pretend payment provider, never real money.

People ask for: payment, payments, checkout, billing, stripe, refund, subscription

| Intent | What it checks | In use |
|---|---|---|
| `payments/charge-and-refund` | {charge} and {refund} keep {total} equal to a ledger, for charges and refunds tried once or twice, a refused amount, and a charge declined after {decline_next}. **Made of:** retry-charges-once, refund-within-charge, bad-amount-refused, declined-changes-nothing, ledger-matches. | [shop](../projects/shop/claims.toml), [node-payments](../examples/node-payments/claims.toml) |
| `payments/signed-messages-only` | {receive} returns a value for each message in {messages} signed by {sign}, and ends with an error when the message is different from the signed one, the signature is missing or the signature is from another message. |  |
| `payments/bad-amount-refused` (part) | {charge} is refused for each amount in {amounts}, and {total} is still 0 after each one. |  |
| `payments/declined-changes-nothing` (part) | When a charge is declined after {decline_next}, {charge} ends with an error, {total} is still 0, and the next charge returns a value. |  |
| `payments/ledger-matches` (part) | For {count} random operations on {charge} and {refund}, {total} is equal to a ledger after each step. |  |
| `payments/refund-within-charge` (part) | {refund} returns a value while refunds of an order add up to no more than its charges, is refused after that, and {total} is never less than 0. |  |
| `payments/retry-charges-once` (part) | When {charge} runs twice with the same order, amount and request key, {total} is equal to the amount, and a charge with another request key adds to it. |  |

Gaps:

- Two charges at the same moment.
- Rules for storing card data.
- Taxes, discounts and currency conversion.
- That your pretend payment provider behaves like the real one.
- Chargebacks and disputes.

## cache

Checks for anything that stores a value under a key for a limited time.

People ask for: cache, caching, memoize, memoise, ttl, redis

| Intent | What it checks | In use |
|---|---|---|
| `cache/basic-cache` | The cache behind {set}, {get}, {delete} and {advance} returns each stored value, returns {miss} when the lifetime is over or the key is deleted, and has no value under the key of another. **Made of:** value-comes-back, value-expires, keys-kept-apart, deleted-value-gone, matches-plain-table. | [shop](../projects/shop/claims.toml), [python-cache](../examples/python-cache/claims.toml) |
| `cache/change-shows-up` | After each call to {write} with a key and a new value, the next {read} of that key returns the new value, and {read} of another key returns the same value as before. | [shop](../projects/shop/claims.toml) |
| `cache/deleted-value-gone` (part) | After {delete} is called with a key, {get} returns {miss} for that key and returns the value stored under each other key. |  |
| `cache/keys-kept-apart` (part) | After {set} has stored a different value under each key in {keys}, {get} returns for each key the value stored under it. |  |
| `cache/matches-plain-table` (part) | For {count} random operations on {set}, {get}, {delete} and {advance}, {get} returns at each step what a plain table returns. |  |
| `cache/value-comes-back` (part) | For each input in {inputs}, after {set} has stored it under a key, {get} returns a value equal to the input. |  |
| `cache/value-expires` (part) | After {set} has stored a value with a lifetime of {seconds} seconds, {get} returns it one second before the lifetime is over and returns {miss} one second after. |  |

Gaps:

- Two programs using the cache at the same moment.
- What happens when the cache server is down.
- Memory use and what is removed when the cache is full.

## uploads

Checks for code that takes files from people. Use a test copy with its own empty folder.

People ask for: upload, file upload, attachment, avatar, images

| Intent | What it checks | In use |
|---|---|---|
| `uploads/content-comes-back` | For each content tried, {download} returns the same bytes that {upload} was given, also after every other file was stored. | [shop](../projects/shop/claims.toml) |
| `uploads/name-stays-inside` | After {upload} of a file with each climbing name, nothing was stored outside the folder that {folder} returns. | [shop](../projects/shop/claims.toml) |
| `uploads/same-name-kept-apart` | After {upload} of two files with the same name, {download} returns for each one its own content. | [shop](../projects/shop/claims.toml) |
| `uploads/size-limit` | {upload} accepts a file of {limit} bytes, {download} returns the same content, and a file of {limit} bytes and one more is refused. | [shop](../projects/shop/claims.toml) |

Gaps:

- Files that hold a virus or a script.
- Files whose content doesn't match their name.
- An upload that stops halfway.
- Who may see a file: use signin/own-data-only.

## failures

Checks for what code does when something it depends on stops answering.

People ask for: error handling, errors, retry, retries, fallback, resilience, outage

| Intent | What it checks | In use |
|---|---|---|
| `failures/dependency-outage` | While the dependency is broken by {break_it}, {action} ends with an error in {errors} after no more than {limit} {attempts}, {state} is the same as before, and after {mend} one action changes it once. **Made of:** failure-is-reported, failure-changes-nothing, retries-stop, recovers-with-one-change. | [shop](../projects/shop/claims.toml) |
| `failures/failure-changes-nothing` (part) | While the dependency is broken by {break_it}, {state} returns an equal value before and after {action}, and while it is not broken {action} changes that value. |  |
| `failures/failure-is-reported` (part) | While the dependency is broken by {break_it}, {action} ends with an error in the list {errors}, and before that it returns a value. |  |
| `failures/recovers-with-one-change` (part) | After an {action} while the dependency was broken by {break_it}, and one after {mend}, {state} returns a value equal to the one after one action with no broken dependency. |  |
| `failures/retries-stop` (part) | While the dependency is broken by {break_it}, one {action} leads to at least one and no more than {limit} attempts, and {attempts} returns how many. |  |

Gaps:

- Slow answers and time limits.
- Failures halfway through a step.
- That someone is told about the failure.

## core

Small checks that fit many kinds of code.

| Intent | What it checks | In use |
|---|---|---|
| `core/setting-defined` | The setting {name} has defined results for {read}: each pair in {values} is used, a missing setting returns {default}, and for each value in {unknown} the result is an error or {fallback}. **Made of:** setting-value-used, setting-missing-default, setting-unknown-refused, setting-switches-back. | [shop](../projects/shop/claims.toml) |
| `core/filter-exact` | For each query in {queries}, {target} returns each item of {items} for which {keep} returns true, and no other item. | [shop](../projects/shop/claims.toml), [self](../self/claims.toml) |
| `core/input-unchanged` | For each input in {inputs}, the input is equal before and after one call to {target}. | [shop](../projects/shop/claims.toml) |
| `core/listed-input-refused` | {target} ends with an error in the list {errors} for each input in {refused}, and returns a value for each input in {accepted}. | [shop](../projects/shop/claims.toml), [self](../self/claims.toml) |
| `core/listed-results` | For each pair in {examples}, {target} returns the second part of the pair when its input is the first part. |  |
| `core/login-required` | For each path in {paths}, {site} sends the page to a request with {signed_in} and sends a refusal to a request without them. | [shop](../projects/shop/claims.toml) |
| `core/only-listed-errors` | For each input in {inputs}, {target} returns a value or ends with an error in the list {allowed}. | [shop](../projects/shop/claims.toml), [self](../self/claims.toml) |
| `core/output-parses` | For each input in {inputs}, the output of {target} is text that the {format} parser of the Python standard library reads without an error. | [self](../self/claims.toml) |
| `core/pages-complete` | Starting without a page token and then using each {next} page token, {read_page} returns every item in {everything} once, in the same order, and then returns no page token. | [shop](../projects/shop/claims.toml) |
| `core/round-trip-equal` | For each input in {inputs}, giving the output of {write} to {read} returns a value equal to the input. | [shop](../projects/shop/claims.toml), [self](../self/claims.toml) |
| `core/run-twice-same-state` | After {reset}, {state} returns an equal value when {action} has run once and when {action} has run twice, and running {action} once changes that value. |  |
| `core/same-output-as-before` | For each input in {inputs}, {after} has an outcome equal to the outcome of {before}. |  |
| `core/secret-not-in-output` | For each input in {inputs}, with the marker put in place of the secret, the marker is not in the output, the error message, the printed text or the log text of {target}. | [shop](../projects/shop/claims.toml) |
| `core/sorted-by` | For each list in {lists}, {target} returns the same items in {order} order of the sort key {key}. | [shop](../projects/shop/claims.toml) |
| `core/setting-missing-default` (part) | {read} returns {default} when the setting {name} is missing. |  |
| `core/setting-switches-back` (part) | When the setting {name} changes from one value in {values} to the next and back again, {read} returns the second part of each pair at each step. |  |
| `core/setting-unknown-refused` (part) | For each value in {unknown}, {read} ends with an error or returns {fallback} when the setting {name} has that value. |  |
| `core/setting-value-used` (part) | For each pair in {values}, {read} returns the second part of the pair when the setting {name} has the first part as its value. |  |

## web

Checks on the HTML a site sends.

People ask for: web, forms, accessibility

| Intent | What it checks | In use |
|---|---|---|
| `web/form-labels` | On each page in {paths}, {site} gives each form field a label with text. | [shop](../projects/shop/claims.toml) |

Gaps:

- Changes made by scripts in the browser.
