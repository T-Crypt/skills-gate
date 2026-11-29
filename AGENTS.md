# skills-gate agent rules

Root rules in `../AGENTS.md` apply. Inside this repository, `VISION.md`, `PLAN.md` and `STATUS.md`
are the source of truth, in that order.

## Read first

1. `STATUS.md` for what is done, tested, and still pending.
2. `PLAN.md` before starting a slice. One slice, one check.
3. `VISION.md` before proposing anything larger.

## Invariants

- One file: `bin/skills-gate`. Python 3.9+, standard library only. No daemon, no GUI.
- The gate stays small. Any change to the always-loaded text is measured with `bench` before and
  after, and the number goes in the commit message.
- The bank and the registry are the source of truth. Harness folders are deployments.
- Trust before load: scan, egress, review, quarantine. A new install path must go through them.
- The tool registry never executes a tool. `tools check` uses `shutil.which` only, and nothing is
  installed automatically.
- No network call without an approved host. `egress` lists the hosts a skill asks for.
- Never commit by default. Project skills stay in `.git/info/exclude` unless the user asks.
- No push and no pull request without the operator's word.

## Checks

```bash
python3 -m py_compile bin/skills-gate
python3 -m unittest discover -s tests        # 115 tests, about 3 minutes
python3 bin/skills-gate --version
```

Run the full suite before a commit that changes `bin/skills-gate`. A three-minute suite is the price
of one file holding the whole product.

## Suggested work, from STATUS.md

The pending list is the backlog. Start with the tests for the new `tools` commands, then the Phase
II benchmark. Do not update `README.md`, `AUDIT.md` or `VISION.md` in the same change unless the
slice is about documentation; when you do, append a dated line rather than rewriting history.

## Research

`docs/research/CAPABILITY-ATTESTATION.md` is a draft RFC, not a plan of record. Prototype work
starts only when the operator picks it up.
