# Phase II status

Date: 2026-11-29. Version: 0.9.0. Base: 0.8.0 (commit 39942ce).

Every item from the previous pending list is resolved. The remaining items below are boundaries or future
work, not incomplete work.

## Resolved

1. **Automated tests for the new surface.** 9 tests cover taxonomy and tool-registry integrity, `tools`
   check/plan/register/unregister, execution sequence and proof output, knowledge lifecycle and secret
   refusal, computer-use plan and evidence verification, curated sources, the technical benchmark and the
   small gate. Total suite: 115 tests.
2. **Phase II benchmark and Phase I comparison.** `bench --technical` scores 13 cases across security,
   engineering, electronics, embedded, hardware reverse engineering and computer use. It reports scenario
   and capability accuracy, profile and skill selection, tool selection, verification coverage, abstain
   behaviour, profile tokens and latency. `bench/phase2_compare.py` runs the same cases against the Phase I
   binary at 39942ce; results are in `bench/phase2-results.json`.
3. **Knowledge layer.** `know add|search|show|list|verify|stale|retire|promote` stores provenance, source
   date, version, hardware revision, confidence and evidence. A secret scan refuses common key and password
   shapes. `promote` writes a draft skill under `drafts/`; it never enters the bank without a separate
   reviewed `add`.
4. **Curated upstream sources.** 16 verified references for security, electronics and embedded work, with
   licence and checked date. `curated adopt` records a knowledge note. `curated install` is limited to the
   installable collection, requires `--yes`, and still goes through the normal scan, egress and review.
5. **Runtime computer-use contract.** `computer-use plan` selects the interface from an explicit ladder and
   returns the evidence contract. `computer-use verify` requires before and after files, a state dump and
   the expected result, and fails on an unchanged screen unless the caller says that is expected. MCP
   exposes `skills_computer_use`.
6. **Documentation.** README has the new commands and the Phase II measurement table. AUDIT has a dated
   completion section. VISION has a dated delivered section. This file is current.
7. **Live bank.** `capability rebuild` and `reindex` ran on the real bank: 156 skills reindexed, 158 in the
   bank, 8 cold. The installed binary at `~/.local/share/skills-gate/live/bin/skills-gate` is now 0.9.0;
   the previous binary is kept as `skills-gate.pre-phase2-complete-20261129`.
8. **Push and PR.** The work is on branch `feat/phase2-technical-intelligence` and is pushed in pull
   request #7: https://github.com/T-Crypt/skills-gate/pull/7

## Measurements

Phase I versus Phase II on the 12-skill fixture bank and 13 cases:

| metric | Phase I | Phase II |
|---|---|---|
| scenario classification | 0.333 | 1.000 |
| capability recall | 0.278 | 1.000 |
| profile selection | 0.250 | 1.000 |
| verification coverage | 0.167 | 1.000 |
| expected skill in top 3 | 0.000 | 1.000 |
| average profile | 0 tokens | 619 tokens |
| average latency | 198 ms | 263 ms |

The fixture bank is shaped for Phase II, so the table shows the coverage gap between the taxonomies, not
a general accuracy claim.

Live bank after rebuild:

- `bench --technical`: scenario 1.000, capability 1.000, profile 1.000, tool recall 0.955, verification
  1.000, abstain 1.000, average profile 450 tokens, 27 ms per case.
- Gate body: 840 tokens. `context`: 840 of the 2,000-token listing budget; no bank skills loaded in this
  repo. The gate template is unchanged from Phase I.
- Test suite: 115 tests pass in 186 s.

## Capability attestation slices A, B and C, 2026-11-29

`capability manifest`, `capability verify` and `capability attest` are in: the `capability.yaml`/`.json` sidecar, a subset parser with
no new dependencies, hygiene checks, and a static comparison of declared permissions against scan and egress
findings. `verify` prints a report with verdict, violations, coverage and limitations, `--json`, exit 0
conformant, 1 non-conformant, 2 no manifest; a clean verdict is conformance, never a safety badge. The RFC
check is a test: a fixture declaring `egress: false` that calls an external host fails with that host named
(`tests/test_attest.py`, 12 tests). `manifest --write` seeds a deny-everything starter with static findings as
comments; `--dry-run`, `--force` and the refuse-with-path pattern apply. `attest` runs one probe under bwrap plus strace (skill read-only, a fake HOME seeded with credential
canaries, no network namespace) and writes file and process events with direct attribution to a JSONL
run file; a canary read is named, a clean probe reads `inconclusive`. A live run needs `strace` on the
host (`sudo pacman -S strace`); sandbox tests skip until it is
installed; they ran here with it, and GitHub runners skip them (no bubblewrap, CI stays green).
`attest` also captures network attempts: the namespace has no route outside, a DNS query is recorded
from its `sendto()` (name parsed from the payload; glibc sends over a connected UDP socket, so the fd
seen at `connect()` is what marks it DNS) and fails in about a second, and `connect()` targets are
recorded from strace. No server is needed: an unprivileged user namespace cannot bind port 53, and
glibc ignores the resolv.conf port option (both measured). The report lists observed egress names.
Method: `docs/research/CAPABILITY-ATTESTATION.md`. Slices D-E (the rules table and SEF record,
install-path integration) are not built.

## Future work, not pending

- The computer-use contract does not drive a GUI. It selects the interface and verifies evidence; the
  agent still uses its own browser or accessibility tools.
- Curated skill collections are not imported automatically. The user must approve an install, and the
  normal vetting still applies.
- The local model rerank is optional and off by default.
- The Phase 5 web view and hardware-in-the-loop rigs are still outside the core.
- The taxonomy inference remains lexical. Ambiguous tasks can still choose the wrong discipline.
- Mobile and iPhone hardware coverage is vocabulary and profiles, not a validated procedure library.
