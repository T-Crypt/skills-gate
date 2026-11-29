# skills-gate architecture audit

Date: 2026-11-28. Version audited: 0.5.0 (commit 84da93f). Test baseline: 60 tests pass
(`python3 -m unittest discover -s tests`, 50 s). Live bank used for evidence: 158 skills, 389 tokens of
always-loaded listing per harness.

This audit covers the request for universal expert orchestration. It says what exists, what is missing,
what is duplicated, where context and security costs come from, why selection is unreliable, and what
must be preserved.

## What already works

- **One gate, many harnesses.** `install_gate` links one small skill into every detected folder;
  `gate`/`ungate` move real skills behind it. `KNOWN_AGENTS` covers 33 harnesses, plus custom agents.
- **Bank and registry.** `bank/<name>` holds copies or links; SQLite holds skills, toggles, events,
  refs, presets, reviews, net approvals, updates, distill state, tags, workspaces, deployments and an
  activity log.
- **BM25 ranking.** `Index` scores name, description, lane, body keywords and tags. `suggest`,
  `search`, `bench` and the hook share it. `confident` applies a bank-size-scaled bar and a ratio.
- **Prompt hook.** `suggest --hook` reads a Claude Code payload, skips slash commands and injected
  messages, never fails the session, and records what it suggested.
- **Trust pipeline.** `scan_tree`, `egress`, `unapproved`, `vet`, `quarantine`, `run_reviewer`,
  `review_pass`, `rollback`, and per-host approvals. High findings block; remote installs need `--yes`.
- **Upstream tracking.** `outdated`, `diff`, `update`, `update_pass`, tree ids, lockfile recovery and
  night review. Applied changes keep the old copy in `cold/` for rollback.
- **Usage and pruning.** `harvest_usage` reads Claude, Pi, OMP and Codex logs without message text;
  `tidy` prunes stale toggles, moves skills cold, holds referenced skills, rebuilds the registry and
  re-gates leaks.
- **Marketplace.** A validated local catalog, live search, install scan and a nightly refresh budget.
- **Peer sync.** Git remote, per-skill three-way merge, shared settings, conflicts that never block,
  and peer-aware usage for cold storage.
- **Distillation.** Recurring command shapes become drafts, with redaction and a local writer.
- **MCP.** A stdio server with seven tools, no daemon, no model required.

## What is incomplete

1. **Task understanding is lexical only.** `suggest` matches words. A task that says "suspicious
   Windows executable" does not contain "malware", "reverse engineering" or "static analysis", so it
   does not reach the security skills. Measured on the live bank:

   ```text
   $ skills-gate suggest "investigate this suspicious windows executable and determine whether it is malicious" --all
   principle-guard-the-context-window   9.38  [principles] ...
   craft-anything                       7.03  [security] ...
   orca-cli                             5.38  [general] ...
   ```

2. **No domain, intent, deliverable or complexity model.** Nothing maps a task to professional
   disciplines, required capabilities, or verification methods.

3. **No composition.** `suggest` returns up to three independent hits. There is no dependency
   resolution, no conflict handling, no minimal set cover, no coverage report, and no profile.
   `PLAN.md` Phase 2 names a `task` command; it is not implemented.

4. **No capability metadata.** Skills carry a lane, a free-text description, body keywords and
   optional user tags. Tags are manually applied, never used for retrieval by capability, and can be
   stale. Lanes are too broad to select expertise (`core` holds review, tests, planning and docs).

5. **Phase 1 is partial.** Slices 1.1 to 1.4 are committed. Deployments, `preview`, activity-log
   export, project commit opt-in and the task/provision/context verbs are not.

6. **Install and repo drift.** The live binary at `~/.local/share/skills-gate/live` is an older
   snapshot without `list`, `tag` or `workspace`, while this repo has them. The installed CLI and the
   checkout are not the same file. This makes operator-visible behavior differ from the repo.

7. **No `harness/` directory.** The request names one; it does not exist. Harness support is the
   `KNOWN_AGENTS` table and the per-harness tests. Tests are one file.

8. **Second-stage ranking is absent.** No optional model rerank, no cache, no fallback path.

## What is duplicated

- **Selection logic** appears in `cmd_suggest`, `hook_suggest`, `cmd_search`, `cmd_bench` and
  `mcp_call`. Each rebuilds an `Index` and applies its own limits. Any new selector must either
  replace these call sites or become a fourth copy.
- **Frontmatter parsing** is scalar-only. `frontmatter` ignores indented YAML lists, so declared
  capabilities, dependencies or conflicts cannot be read without a new parser path.
- **Skill text extraction** is split between `body_keywords` (headings plus opening) and `frontmatter`
  (description). Capability inference needs both plus name and tags.
- **Command registration** for `tag` is written twice (top level and under `skills`). This is
  mechanical duplication, not a correctness bug.
- **Quality signals** are scattered: `risk` column, `reviews.verdict`, `uses`, `pinned`, `tokens`.
  No single function turns them into a selection score.

## What creates unnecessary context overhead

- **The gate body lists every skill name per lane.** It is 389 tokens at 158 skills. It grows with the
  bank, and it teaches names rather than capabilities. It also duplicates the lane files.
- **`use` prints the whole playbook plus a file list.** That is correct for loading, but a profile must
  not load five playbooks up front. Selection has to be staged.
- **No profile budget.** `suggest` has a limit but no token budget. `context_budget` is in
  `VISION.md`, not in `DEFAULT_CONFIG`.
- **The hook emits a bullet per suggestion on every matching prompt.** Composition should replace
  several bullets with one compact profile line, not add to them.

## What introduces security weaknesses

- **Skill text is untrusted input to the prompt.** Descriptions, headings and bodies are injected by
  the hook and by `use`. The scanner catches known injection patterns, but a skill can still phrase an
  instruction that reads like system guidance. A composed profile must quote only short, sanitized
  metadata and mark it as data.
- **No provenance on selection.** A high-risk or never-reviewed skill can be suggested as readily as a
  reviewed one. `risk` is stored but not used by `suggest`.
- **The reviewer is optional and pending installs are allowed by default**
  (`trust.review_pending = allow`). This is a deliberate usability trade-off, but profiles must show
  it.
- **Optional model calls must stay local.** There is no rerank yet; when one is added it must refuse
  non-local endpoints unless explicitly allowed, and must never send full playbooks.
- **MCP `skills_use` returns a playbook with no risk or network warning** in its text, unlike the CLI
  `use`, which appends the network notice. The MCP path should reuse the CLI path (it does) but the
  notice is only in stdout; verify it survives.

## What prevents reliable expert selection

1. **Vocabulary gap.** Task words and skill words rarely match. The live test above proves it.
2. **No synonym layer.** "Malicious executable" does not reach malware analysis; "dashboard" does not
   reach data visualization; "a11y" does not reach accessibility.
3. **No multi-domain composition.** A dashboard task needs design, frontend, data visualization,
   accessibility and testing. BM25 returns one or two of them.
4. **No quality weighting.** Usage count is a tiny bonus; risk and review verdict are ignored.
5. **No minimality.** Three separate hits can overlap heavily or contradict each other.
6. **No staged loading.** Everything is either always-on or fully printed.

## What should be preserved

- The one-gate model, the bank, the schema and all existing tables.
- BM25 as the cheap first stage. It is fast, offline and already tuned.
- The hook contract: never block, never fail, stay quiet on no match.
- All trust gates, approvals, quarantine, rollback and scan rules.
- Usage harvesting, pruning, peer sync and distillation.
- `--json` output, dry-run conventions and the existing command names.
- Standard library only, no daemon, no required model.

## What should be improved

1. **Add a capability taxonomy** with domains, capabilities, intents, deliverables and scenarios.
   Infer capabilities from existing text; allow frontmatter and user overrides.
2. **Add an orchestrator** that analyzes a task, retrieves with BM25 plus capability coverage,
   resolves dependencies and conflicts, selects a minimal set, and reports gaps and verification.
3. **Add expert profiles** as temporary compositions of bank skills, with named templates
   (principal engineer, malware reverse engineer, UI/UX designer, and the rest) that are queries, not
   permanent personas.
4. **Keep the profile compact.** Name the selected skills and the load command; do not print their
   playbooks. Add a token estimate and a staged load plan.
5. **Add optional local rerank.** Off by default, loopback-only, JSON output, hard fallback to the
   rule-based order.
6. **Wire it into the hook and MCP.** One compact profile line for multi-domain prompts; a
   `skills_orchestrate` tool; no extra call for simple prompts.
7. **Use quality signals.** Risk, review verdict, usage and token cost affect the score, with small
   weights so relevance still dominates.

## Reference points for the taxonomy

- **Hallmark** (`Nutlope/hallmark`, MIT): an anti-slop design skill with a hard floor, themes, and
  browser linting. Its capability vocabulary (visual design, anti-generic UI, accessibility,
  responsive layout, design critique) is used in the design domain. The bank already has a `hallmark`
  skill; the orchestrator should select it for page and redesign work without making it a permanent
  persona.
- **pstack** (`backnotprop/pstack`, MIT): a set of engineering principles and playbooks. Its
  principle names (prove it works, fix root causes, test behavior, explain the number, guard the
  context window) map to verification and workflow capabilities. The bank already has `poteto-mode`
  and the `principle-*` skills; the orchestrator treats a workflow skill as at most one spine, not as
  a replacement for domain specialists.

## Status after the orchestration pass (2026-11-28)

Implemented on top of the same schema and CLI:

- A capability taxonomy: 16 domains, 137 capabilities, 29 task scenarios, 18 expert-profile templates.
  Capabilities are inferred from name, description, headings, lane prior and tags, and can be declared
  in SKILL.md (`capabilities:`, `requires:`, `conflicts:`) or overridden with `capability set`.
- `orchestrate`, `profile list|show` and `capability list|show|set|clear|rebuild`.
- Rule-based task analysis (intent, domain, scenario, deliverable, complexity, verification, safety),
  BM25 as first-stage retrieval, capability coverage and quality scoring, dependency and conflict
  resolution, near-duplicate suppression, gaps and a staged load plan.
- Optional loopback rerank through an OpenAI-compatible endpoint. Off by default, JSON-only, and a
  no-op on any error.
- Hook and MCP integration: one compact profile line for multi-step prompts, and
  `skills_orchestrate`, `skills_profile`, `skills_capability`.

Measured on the 158-skill reference bank:

- Always-loaded listing: 389 tokens per harness (unchanged).
- Gate body: 840 tokens when read, down from 1,489. Skill names moved behind `lane <name>`.
- Expert profile: 368 to 722 tokens of text for the malware, dashboard, code-review, copy-edit and
  video examples; the hard cap is 1,400.
- Latency: 180 to 300 ms for `orchestrate` after the capability index exists; about 2.2 s once when
  the index is first built. The hook profile path is under 1 s and only runs for a confident,
  multi-skill prompt.
- Precision checks on the reference bank: the malware prompt selects
  `reverse-engineer-anything` plus `technical-writing` and reports the missing malware-analysis
  skill; the dashboard prompt selects `ui-ux-pro-max` plus a frontend performance skill; a typo
  selects one editing skill; "review this contract for legal risk" abstains.

## Phases 1 to 4 pass (2026-11-28)

- `context` reports listing and body tokens against `context_budget` (default 2000); `on` warns on
  overflow and `suggest` stops before the next skill crosses it.
- `task` turns one string into a profile, bank skills and gap-focused market matches, then installs
  and deploys only after the user's yes. `provision`, `deploy` and `undeploy` track per-agent and
  per-project deployments; `status` reports live, missing and unmanaged.
- `preview`, `logs export`, `backup`, `restore`, `import` and project `--commit` opt-in are in.
- Tidy now considers cold candidates by days unused divided by token cost, auto-pins repeated use
  across projects, sends task-installed skills cold after 30 days, and keeps a project manifest's
  skill live. `suggest --json` reports `skipped_for_budget`.
- Check: 100 end-to-end tests pass; `node --test harness/hadal/skills-gate.test.ts` passes.

Still open:

- `self-update` (optional in `PLAN.md`) and the deferred Phase 5 web view are not built.
- The capability inference is still lexical. Lane priors, curated name hints and declared metadata
  reduce the errors, but a model rerank is the next step for ambiguous cases. It stays optional.

## Expert orchestration completion pass (2026-11-28)

- Fail-closed trust: `trust.review_pending` defaults to `block` for unattended remote installs when no
  reviewer verdict exists. `--allow-risky` is the explicit override after reading the report.
- Trust commands: `trust` shows publisher, source, ref, hash, current review state, approved hosts,
  license and outcomes; `outcome` records task results; `remove` clears the old approvals.
- Quality now weights outcomes over load counts; a failing outcome does not refresh last-used time.
- L0/L1/L2 are explicit in `orchestrate` and `profile show`, with distinct token costs and the same
  profile budget.
- Security catalog: 16 domains and 137 capabilities. Added application security, secure SDLC, threat
  hunting, SIEM, YARA/Sigma, protocol analysis, identity/AD/Entra, container, Linux, cryptography,
  security architecture, hardening, compliance and risk assessment, with five matching scenarios.
- Automation domain: scripting, API integration, workflow automation and CI/CD.
- `duplicates` recommends near-duplicate pairs; `gaps` records capabilities the bank repeatedly
  cannot cover. Neither deletes anything.
- `bench --orchestrate` reports recall, precision, MRR, false activation and missed capability.
- 100 tests pass; the HADAL harness test passes.

## Phase II completion pass (2026-11-29)

Version 0.9.0. The audit is now closed against the Phase II pending list:

- Taxonomy: 313 capabilities, 22 domains, 43 scenarios, 33 profiles and 22 verification profiles. New
domains are electronics, embedded, hardware reverse engineering, computer-use, systems and low-level.
Scenarios cover firmware reproduction and extraction, PCB and circuit review, board bring-up, component
identification, I2C debug, mobile research, FPGA, kernel work, SOC investigation and computer-use work.
- Composition: scenario-nominated experts lead the profile, complex tasks can carry three experts, and
the result shows an execution sequence, required and optional skills, and the proof each discipline needs.
- Tool registry: 106 tools with capabilities, purpose, platform, risk, network reach and a PATH-only
health check. `tools list|show|check|plan|register|unregister` never executes or installs a tool. A tool
that adds no new needed capability after a better one is skipped, so the list stays short.
- Knowledge: `know add|search|show|list|verify|stale|retire|promote` stores provenance, version, hardware
revision, confidence and evidence. A secret scan refuses common key and password shapes. Promotion writes
a draft skill under `drafts/`; it never enters the bank without a separate reviewed `add`.
- Computer use: `computer-use plan` selects an interface from an explicit ladder and returns the evidence
contract. `computer-use verify` requires before and after files, a state dump and the expected result,
and fails on an unchanged screen unless the caller says that is expected. MCP exposes the same plan.
- Curated sources: 16 verified upstream references for security, electronics and embedded work, with
licence and checked date. `curated adopt` records a knowledge note; only `trailofbits/skills` is an
installable collection, and only after `--yes` and the normal install vetting. Reference-only sources
refuse install.
- Benchmark: `bench --technical` measures scenario, capability, profile, skill and tool selection, plus
verification coverage, profile tokens, latency and false activation. `bench/phase2_compare.py` runs the
same 13 cases against the Phase I binary at 39942ce.

Measured comparison on a 12-skill fixture bank:

| metric | Phase I | Phase II |
|---|---|---|
| scenario classification | 0.333 | 1.000 |
| capability recall | 0.278 | 1.000 |
| profile selection | 0.250 | 1.000 |
| verification coverage | 0.167 | 1.000 |
| expected skill in top 3 | 0.000 | 1.000 |
| average profile | 0 tokens | 619 tokens |
| average latency | 198 ms | 263 ms |

The fixture bank is shaped for Phase II. Read the table as a coverage gap between the taxonomies, not as
a general accuracy estimate. On an empty bank, `bench --technical` still scores scenario, capability,
profile, verification, tool and abstain behaviour; skill recall is reported only for skills present in
the bank.

Security boundaries kept: taxonomy and tool text stay out of the always-loaded gate; `tools check` uses
`shutil.which` and file existence only; curated references are not copied; a promoted knowledge note is a
draft; computer-use claims require observed evidence. The inference remains lexical, so ambiguous tasks
can still choose the wrong discipline. The optional local rerank remains off by default.

Checks: 115 tests pass (`python3 -m unittest discover -s tests`, 186 s). The comparison script completed
with no network and no model call.
