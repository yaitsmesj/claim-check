# Share a pack

**Inside your project.** Keep the folder next to your claims file and name it there:

```toml
packs = ["my-pack"]
```

**For everyone.** Publish it as a Python package with one extra line, and `claim-check list` shows it once it is
installed. [examples/own-pack](../examples/own-pack) is a complete package:

```toml
[project.entry-points."claim_check.packs"]
web-text = "claim_check_web_text"
```

**In this repository.** Open an issue first if it is a new pack. A good fit for this repository is something many
projects ask for, with a sentence that needs no knowledge of one product.

Installed packs contain code that runs on the user's computer. Look at a pack before you install it.
