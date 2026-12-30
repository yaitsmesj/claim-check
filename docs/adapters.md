# Connecting your code

A claim needs to know what to call. These are the ways.

| Your code | Write | Good for |
|---|---|---|
| Python function | `target = "python:module:function"` | Python projects. The folder of the claims file is searched first |
| Any program | `target = { command = ["node", "slug.js"] }` | One input in on standard input, one answer out |
| Any program that keeps state | `get = { session = ["node", "adapter.js"], call = "get" }` | Packs such as `cache` and `payments` |
| Website | `site = "http://localhost:3000"` | `core/login-required` |
| Website that must be started | `site = { start = "python:adapter:start_site" }` | The function starts a test copy and returns its address |

**Commands** get text by default. Add `json = true` to send and receive JSON. An exit code other than 0 is an error
called `exit 1`, `exit 2` and so on. Give a refusal a number of its own, such as 3: a crash is `exit 1` too.

**Sessions** stay running. For each call they read one line and print one line:

```text
in:   {"call": "charge", "args": ["order-1", 500, "key-1"]}
out:  {"value": null}
out:  {"error": "RangeError", "message": "more than was paid"}
```

[examples/node-payments/adapter.js](../examples/node-payments/adapter.js) is a complete one, about 30 lines. A larger one, in Python: [the shop](../projects/shop/adapter.py). Print
nothing else on standard output; use standard error for logging.

**Started programs** run in the folder of the claims file, with your environment variables. They don't see the packages that are
installed next to claim-check. To compare two versions of a library, start each program with the Python of its own environment.

## Tips

- **Code you don't fully trust** needs a throwaway container or virtual machine with no network and no keys in it. claim-check
  has a time limit and ends every program that a claim started, but it is no sandbox.
- **Use a fake clock** for anything with a lifetime, and make sure the code really uses it. Ours didn't once, and the
  check rightly reported that nothing expired.
- **Read results from the outside.** Let `total` ask the pretend payment provider, not your own code, or your code is
  marking its own work. If the code also keeps its own list of payments, that needs a claim of its own: the provider can't
  show that a declined charge was recorded anyway.
- **Use a test copy.** Checks call your code hundreds of times, and a passing check runs twice.
- **Async functions and generators** have not run yet when they return, so a claim about one could not run. Give a function
  that finishes the work: `asyncio.run(...)` or `list(...)`.
- **Numbers from JavaScript:** 1.0 and 1 are the same there, but they are different values in Python.
- **The report names the adapter**, because that is what it calls. Check that the adapter calls the real code.
