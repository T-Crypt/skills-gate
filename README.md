<p align="center"><img src="assets/banner.svg" alt="skills-gate: a lit stone archway stands in front of a dark archive of skill cards on lane shelves (core, docs, media, ops, web, principles, security). One card, code-review, leaves its shelf, passes through the gate and reaches a terminal where skills-gate suggest ranked it for the prompt. Footer: 158 skills banked, 840 tokens for the gate, one gate." width="100%"></p>

<p align="center">
  <a href="https://github.com/T-Crypt/skills-gate/actions/workflows/test.yml"><img src="https://github.com/T-Crypt/skills-gate/actions/workflows/test.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-7ad4f2?labelColor=0a1017" alt="Python 3.9 or later">
  <img src="https://img.shields.io/badge/dependencies-none-7ee8ac?labelColor=0a1017" alt="No dependencies">
  <img src="https://img.shields.io/badge/harnesses-33%20known-e8b56f?labelColor=0a1017" alt="33 known harnesses">
  <img src="https://img.shields.io/badge/agents-CLI%20%C2%B7%20hook%20%C2%B7%20MCP-e8b56f?labelColor=0a1017" alt="CLI, prompt hook and MCP">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-c4a1ff?labelColor=0a1017" alt="MIT licence"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp; <a href="#how-it-works">How it works</a> &nbsp;·&nbsp; <a href="#what-it-does">What it does</a> &nbsp;·&nbsp; <a href="#the-marketplace-catalog">Marketplace</a> &nbsp;·&nbsp; <a href="#compared">Compared</a> &nbsp;·&nbsp; <a href="#commands">Commands</a> &nbsp;·&nbsp; <a href="#phase-ii-technical-expertise-tools-and-knowledge">Phase II</a> &nbsp;·&nbsp; <a href="#config">Config</a> &nbsp;·&nbsp; <a href="#layout">Layout</a>
</p>

# skills-gate

**One skill in front of all of them.** Agents load every skill folder they can see. A hundred skills
means a hundred descriptions in every session and a menu too long to use. skills-gate moves the bank
behind one gate skill. A prompt hook ranks the bank and names the two or three skills that fit. The
agent loads a playbook only when it needs one, and a nightly pass retires what nobody uses.

Upstream skills change, and an agent follows whatever the new version says. Every night skills-gate
checks each source, sends the diff to a local model, and applies the change only when the model passes
it and nothing else is off: no new host, no higher scan risk, no local edits. Anything else waits in
quarantine with its diff. `rollback` undoes an update in one command.

Before the gate, 148 skills cost 14,250 tokens of listing in every session. Now 158 skills cost 840.

One Python file, standard library only, a SQLite registry. No GUI, no daemon. The core needs no model
and no GPU; the optional reviewer calls a local model server you already run (any OpenAI-compatible
endpoint), never a cloud one.

## Quick start

```bash
git clone https://github.com/T-Crypt/skills-gate
ln -s "$PWD/skills-gate/bin/skills-gate" ~/.local/bin/skills-gate
skills-gate init               # ~/.skills-gate, plus the gate skill in every harness folder found
skills-gate gate --dry-run     # what would move behind the gate
skills-gate gate               # move it (undo: skills-gate ungate)
skills-gate hook --write       # Claude Code: rank the bank on every prompt
skills-gate timer              # nightly tidy, updates, marketplace refresh (systemd user timer, or cron)
skills-gate market refresh --budget 2000   # optional: validate the most popular 2,000 now (~10 min)
```

Then work as usual. When a prompt matches, the agent sees a short note before it starts:

```text
skills-gate: banked skills that match this request. If one fits, load it with
`skills-gate use <name>` before you start; ignore them if they do not fit.
- code-review [core]: Review the changes since a fixed point (commit, branch, tag, or merge-base) ...
```

## How it works

<p align="center"><img src="assets/how-it-works.svg" alt="How skills-gate works. On every prompt: you type the task, the hook runs skills-gate suggest in about 79 ms on the CPU, BM25 ranks the bank and shows only matches above a bar, the agent loads a playbook with use or keeps it on with on, and the load is counted. Into the bank: skills.sh, gh skill, git URLs and folders pass an install scan; high findings block and remote installs need the user's yes; outdated, diff and update keep skills current. Every night at 04:17 tidy reads usage from Claude, Pi, OMP and Codex logs, holds referenced skills, switches off stale toggles and cools unused skills. A session pays 840 tokens for the gate; listing 148 skills cost 14,250. Banks sync between machines through a private git remote." width="100%"></p>

1. **You type the task.** In Claude Code the `UserPromptSubmit` hook passes the prompt to
   `skills-gate suggest --hook`. It answers in about 80 ms and prints nothing when no skill clears
   the bar, so most prompts cost nothing.
2. **The bank gets ranked.** BM25 ranks each skill by name, description, lane and playbook
   headings. A word that is rare in skill names counts extra, so "write a skill" finds `skill-creator`
   even though most descriptions say "skill". Skills already on in the project, and the always-on set,
   are not suggested again. For a multi-step task, `orchestrate` adds a capability layer: domain,
   scenario, intent and deliverable, then coverage, quality, dependencies and conflicts. It selects at
   most five and abstains when the signal is weak.
3. **The agent loads what fits.** `skills-gate use <name>` prints the playbook once and changes
   nothing on disk. `skills-gate on <name>` links it into the project for a run of work, and
   `--save` writes it to the project's `.skills-gate.json`. `task "<task>"` goes one step further:
   it shows the expert profile and relevant market gaps, then installs, deploys and records the
   plan after the user says yes. `provision` deploys a set without the market step.
4. **The tidy keeps score.** Every load, from any harness, counts. Skills switched on but idle for
   14 days switch off, and skills nobody has loaded in 120 days move to cold storage, unless you
   pinned them or something references them. A skill installed by `task` goes cold after
   `task_cold_days` (30); heavy skills are considered first, and repeated use across projects pins
   a skill automatically. `context` reports the listing and body cost against `context_budget`.
5. **The night keeps them current.** The same tidy checks every skill with a known upstream. A change
   reaches the bank only after the install scan and your local reviewer have read it; the rest waits
   for you in quarantine.

Harnesses without hooks still see the gate skill. Its body lists the lanes and their counts; `lane
<name>` lists the names. The gate is 840 tokens, listing and body. Harnesses without a shell can use
`skills-gate mcp`.

**HADAL.** HADAL has no prompt hook to write, and it keeps its sessions in its own database, where `tidy`
cannot count loads. The drop-in `harness/hadal/skills-gate.ts` does both jobs. Before each request it
adds the `suggest --hook` note to the newest message, for that request only. After each `read` of a
`SKILL.md` it runs `skills-gate seen <path> --via hadal`. Copy it into `~/.hadal/extensions/` and turn
it on in Menu → Extensions. `node --test harness/hadal/skills-gate.test.ts` runs it in a throwaway
HADAL (`HADAL_SRC` points at the checkout).

## What it does

**Composes an expert profile**
- **One task, the right disciplines.** `orchestrate "<task>"` reads the task into a domain, a
  scenario, an intent, a deliverable and a set of required capabilities. It then composes a small
  team from the bank: up to three specialists, a verification skill, a writer when the task needs a
  report, and at most one workflow spine. The output names each skill and its load command; it does
  not print the playbooks.
- **The selector filters before it ranks.** It uses capability coverage, not words alone. It filters by lane
  domain, requires a core claim for security work, drops near-duplicates, applies declared
  `requires:` and `conflicts:`, and abstains when no domain or scenario is clear. A dashboard task
  does not pull a malware analyst; "review this contract" does not pull a code reviewer.
- **Named profiles, not permanent personas.** `profile list` shows 33 templates (Malware Reverse
  Engineer, Application Security Engineer, PCB Design Engineer, Firmware Reverse Engineer, UI/UX
  Designer, and more) and how much of each the current bank can cover. `profile show <name>` composes
  one on demand.
- **Capability metadata.** `capability list`, `show`, `set` and `clear` inspect or override the
  capabilities inferred from a skill's name, description, headings, tags and front matter. A skill
  can declare `capabilities:`, `requires:` and `conflicts:` in its SKILL.md.
- **Tools and observed results.** A profile names the tools for its core capabilities, with a PATH
  check and install hint. `tools plan` repeats the list for any task. For GUI work,
  `computer-use plan` selects the interface and `computer-use verify` checks before and after files, a
  state dump and the expected result before the agent claims success.
- **Knowledge with provenance.** `know` stores chip pinouts, protocol notes and measured facts with
  source, date, version, hardware revision, confidence and evidence. `curated` adds verified upstream
  references. Only a reviewed `promote` turns a note into a skill draft.
- **Measured overhead.** On the live 158-skill bank a profile averages 450 tokens, and the budget caps
  it at 1,400. A warm profile takes about 30 ms; the first run after a bank change rebuilds the
  capability index and takes longer. The optional local rerank is off by default and falls back on any
  error.
- **Three loading levels.** L0 is names and load commands. L1 adds the selected description. L2 adds
  the procedures and the full playbook is still only read with `use`. `--level` picks one; the
  profile budget never drops a selected skill, only detail.
- **Quality from outcomes.** `outcome <skill> pass|fail` records what happened. The quality score
  uses risk, reviewer verdict, task outcomes and description strength; load counts add only a small
  confidence term. A failing skill does not refresh its last-used time, so it can go cold.

**Provisions from a task**
- **One command to a working setup.** `task "<task>"` composes the profile, lists the bank skills and
  the market entries that fill a gap, and waits for a yes. Then it installs, deploys, writes
  `.skills-gate.json` and records the action. `--dry-run` shows the same plan without changing
  anything. Market matches are narrowed to the first gap, so a malware prompt does not offer a
  generic "investigate" skill.
- **Deployments are tracked.** `deploy`, `provision` and `task` record each link per agent and
  project. `status` says live, missing or unmanaged; a real folder is never replaced.
- **The budget is visible.** `context` reports the listing and body tokens for the current project,
  `on` warns when the total crosses `context_budget`, and `suggest` stops before the next skill
  would cross it.
- **The log is portable.** `logs export` writes a zip with a CSV and a JSON summary; `backup`
  writes the bank, registry, tags, deployments and config; `restore` puts back any cold copy.
- **Duplicates and gaps.** `duplicates` names near-duplicate pairs and recommends, never deletes.
  `gaps` counts capabilities that real tasks needed and the bank could not cover; the next `task`
  searches the market for the first one.

**Finds the right skill**
- **Prompt-time suggestions.** `suggest` ranks the bank for a task; `suggest --hook` reads Claude
  Code's hook payload and never blocks or fails a prompt. The hook stays quiet on the harness's own
  messages (a leading `[`) and never re-names a skill the prompt already names. It composes a profile
  only from corroborated domain evidence: one `ui` or `browser` token does not become an expert
  profile. `hook --write` and `hook --remove` edit `~/.claude/settings.json` and keep a backup.
- **A benchmark on your prompts.** `bench cases.jsonl` scores the ranker: recall@1,
  recall@k, MRR, and how often a suggestion fires and is right. On 28 real prompts against a
  148-skill bank: recall@3 0.93, and 25 of 26 fired suggestions named a correct skill. That bench
  also tuned the defaults, so treat the numbers as a ceiling until you run your own.
- **Lanes with names.** The gate skill carries a lane table. `lane <name>` lists one line per skill
  with size, uses and risk.

**Counts real use, everywhere**
- **Usage from every harness.** `tidy` reads tool calls from Claude Code, Pi, OMP and Codex session
  logs: the Skill tool, and any call that opens a `<skill>/SKILL.md`. It reads tool names and
  arguments, never message text, and counts each call once even when a resumed session copies
  history into a new file.
- **References hold skills.** A skill named in your role prompts (`skills-gate/bank/<x>`,
  `skills-gate use <x>`), linked from another tool's folder, or listed in a project manifest never
  goes cold. `remove` refuses it without `--force`, and `show` says who depends on it.
- **`stats`.** Loads per harness, the most used skills, what goes cold in the next 30 days, the
  suggestion hit rate, and what the trust layer did in the window: blocked calls, approvals, holds.

**Installs carefully**
- **A local marketplace catalog.** It holds every skill skills.sh lists (20,000 on
  the day this shipped), refreshed nightly and validated skill by skill before search offers it. See
  [the marketplace catalog](#the-marketplace-catalog). `search --market --live` asks skills.sh and
  `gh skill search` directly, merges and caches the answers for a day.
- **An install scan.** Before any skill reaches the bank, skills-gate checks every file for
  pipe-to-shell, decode-and-run, reverse shells, credential reads, env exfiltration, destructive
  commands, prompt injection, hidden or bidirectional unicode, encoded blobs and executables.
  Scripts and docs get different rules. A high finding blocks the install until you pass
  `--allow-risky`; a remote install needs `--yes`, which an agent passes only after you agree.
  `audit` scans the whole bank and records a risk level per skill.
- **Archives too.** `add` takes a `.zip` or `.skill` file (a zipped skill folder, the format Claude
  exports). Entries that would land outside the archive, and links, are refused before anything is
  written.

**Updates itself, judged locally**
- **Every skill gets an upstream.** Remote installs record the repo, path, commit and the folder's
  git tree id. Skills you installed with `npx skills` before skills-gate get theirs from its lock
  file (`~/.agents/.skill-lock.json`), which records the same tree id. That id says exactly whether
  upstream moved and whether your bank copy has local edits, with no guessing from timestamps.
  A skill whose folder moved inside its repo is found again by name.
- **The change is what gets reviewed.** The reviewer receives the diff against your installed copy,
  plus the new version for context, so it judges what the update adds: a new host, a
  download-and-run step, a credential read, an instruction to skip confirmation.
- **Applied only on a pass.** The nightly pass (`update.nightly`: `auto`) applies an update when the
  install scan is clean, the change adds no host you have not approved, the scan risk does not rise,
  the bank copy has no local edits, and the local reviewer answered `pass`. Without a reviewer
  configured, nothing is applied unattended. Up to `update.max_reviews` (10) reviews run a night;
  the rest wait for the next one.
- **Held with its diff.** Everything else goes to quarantine once per upstream version.
  `quarantine show <entry>` prints why it was held, the reviewer's note and the diff;
  `quarantine release` takes it, `quarantine rm` drops it and that version is never offered again,
  on any peer.
- **One-command undo.** Every update keeps the previous copy in `cold/` with a note of where it
  came from. `rollback <skill>` restores it and skips the version you rolled back from; a newer
  upstream version is offered as usual.
- **By hand.** `outdated` lists what changed upstream and what you edited, `diff` shows it, and
  `update` runs the same vetting with you deciding. `update.nightly` set to `hold` holds every
  update for you, `check` only reports, `off` skips the pass.
- **It tells you.** Set `notify_cmd` and a tidy that held an update or wrote a draft runs it once
  with a one-line summary (`notify-send`, a phone push, anything that takes an argument).

**Never calls out without approval**
- **Egress needs your yes.** Every bank skill is scanned for the hosts it would dial. The default
  policy is `deny`: a skill that calls an external host is held at install, and `use` prints a
  warning telling the agent not to run its network commands until you approve (`skills-gate net`,
  `skills-gate net allow <skill> [host]`). Local and tailnet addresses never count. XML namespace
  URIs (OOXML, W3C, Dublin Core) are identifiers, not call targets.
- **Quarantine first.** A new or updated skill is vetted in `quarantine/`: install scan, egress
  against your approvals, then an optional local-model reviewer. Nothing reaches the bank while a
  block stands; `quarantine release <entry>` after you read the report.
- **Fail closed when no review completes.** `trust.review_pending` defaults to `block`: an
  unattended remote install with no reviewer verdict is held. Configure `trust.review_cmd`, or read
  the skill and pass `--allow-risky` yourself. Local folders and interactive installs still show
  the scan before you decide.
- **A local reviewer, not a cloud one.** Point `trust.review_cmd` at any command that reads the
  skill folder and answers one JSON line. The bundled `skills-gate-review` asks your llama-swap
  `review` model to judge the skill as untrusted agent content: telemetry, exfiltration, prompt
  injection, obfuscation. The skill is read, never run; when the model is down the verdict is
  `skipped`, never a guess. `review --changed` vets by hand; with a reviewer configured the
  nightly `tidy` reviews up to `trust.nightly_review` changed skills by itself.
- **The gate skill states the rule.** Every harness sees the same instruction: a skill never
  calls out without your approval, and agents may never pass `--allow-net` or `--allow-risky`.
- **You can audit the week.** Blocked uses, approvals, revokes and holds land in an event log;
  `stats --days 7` sums them next to usage and the suggestion hit rate.

**Learns from your work**
- **Workflows you repeat become skill drafts.** Once a week the tidy mines the last 14 days of
  session logs from every harness and every project on the machine. It reads the same tool-call
  arguments as usage counting, never message text. Each shell call becomes a command shape (program,
  subcommands, flags; paths and values dropped). Shapes that run together in 5 sessions across 2
  projects become one candidate workflow. Shell built-ins, ad-hoc `python3 -c` scripts and git
  plumbing are not workflows on their own. A candidate a bank skill already covers is shown as
  covered and never drafted.
- **Drafts, not installs.** Up to 3 drafts a week land in `~/.skills-gate/drafts`, with secrets
  redacted (tokens, `*_TOKEN=` values, auth headers, URL credentials). Set `distill.draft_cmd` to
  the bundled `skills-gate-draft` and a local model (llama-swap `agent` by default) writes the
  playbook: steps, why each runs, how to tell it worked. Without it, or when the model is down,
  you get a plain template. `distill show NAME` reads one; edit it in place. Then run
  `distill accept NAME [--lane L]` (full vetting, then the bank, then your other machines on the
  next sync) or `distill reject NAME` (never proposed again, on any peer).
- **By hand.** `skills-gate distill --dry-run` lists what recurs and what already covers it;
  `--days 30` widens the window.

**Fits how you work**
- **Project manifests.** `.skills-gate.json` lists a project's skills and where to get them.
  Commit it; `project sync` on another machine installs what is missing and links the rest.
  Project links go into `.git/info/exclude`, never into your `.gitignore`.
- **Presets and lanes.** `preset save review-kit code-review blast-radius`, then
  `on --preset review-kit` or `on --lane media`.
- **One bank on every machine.** Point every machine at one private git repo and they act as peers:
  `skills-gate join <git-url> --all` on a new machine sets the remote, takes the bank, gates the
  harness folders, writes the hook and installs the timers. A three-way merge per skill takes the
  side that changed; when both changed, skills-gate keeps yours, saves theirs in `conflicts/` and
  waits for `--theirs` or `--mine`. The same merge runs key by key over the shared settings
  (always-on set, prune and cold windows, trust policy, suggestion tuning, marketplace), network
  approvals and revokes, presets, and each skill's lane and pin. Paths stay per machine. A skill
  banked on one peer is banked on every peer: the content scan still runs on arrival, and a skill
  whose network use you have not approved arrives with the same `use` warning it has at home,
  not as a quarantine hold. Each peer reports its usage and its references, so the nightly tidy
  sends a skill to cold storage only when no machine has used, pinned or referenced it.
  `skills-gate peers` lists the machines and says whether this one is in step. The timer pulls
  before the tidy and pushes after it, and an hourly push keeps peers in step during the day; a
  push with nothing new makes no commit. Secrets (`.env`, keys, tokens) and files
  over 10 MB stay home, and an empty remote never empties your bank.
- **33 known harnesses.** `agents` lists the ones on this machine (Claude Code, the shared
  `~/.agents` folder, Codex, OpenCode, Pi, OMP, Cursor, Gemini, Copilot, Windsurf, Roo, Cline,
  Goose, Kiro, Qwen, Trae, Amp, Antigravity, Droid, Continue, Crush and more), with what is
  installed and what is gated; `--all` shows the rest. `agents add cursor` gates one more. The
  folders added in 0.5 come from skills-manager's adapter table.
- **MCP.** `skills-gate mcp` serves suggest, orchestrate, profile, capability, use, search, lane,
  show, on, off, task, provision, context, preview, workspace and computer-use over stdio. Skip it in
  harnesses with a shell: the CLI costs no context until called.

## The marketplace catalog

`skills-gate market refresh` runs every night after the tidy, in two passes.

1. **Gather.** It reads the skills.sh sitemaps (about 1.7 MB) and any repos you list in
   `market.repos`, your own org or a private one. A skill it has not seen before gets a first-seen
   date.
2. **Validate.** Up to `market.budget` skills per night (400 by default), the most popular first,
   then anything last checked 14 days ago. For each one skills-gate reads the repo's metadata and
   file tree, finds the skill's folder (by folder name, or by the `name` in each SKILL.md), fetches
   the real SKILL.md and judges it:

   | Check | Result |
   |---|---|
   | front matter has a usable `name` and a `description` | fail without them |
   | the install scan on the playbook text (injection, hidden unicode, pipe-to-shell, ...) | high finding: fail; medium: warn |
   | description length, playbook length, file size | warn when thin or huge |
   | binaries in the folder, folder over 20 MB, archived repo | warn |
   | listed on skills.sh but gone from the repo | fail |
   | scripts present, no licence, name differs from the listing | noted |

   When a skill's SKILL.md changes upstream, the next check marks it updated.

The first run validated 150 skills in 44 seconds with about 50 GitHub API calls; raw file
reads cost no quota. `gh` makes the calls authenticated (5,000 an hour); without it, set
`GITHUB_TOKEN` or the budget will hit GitHub's 60-an-hour limit.

```bash
skills-gate market                 # stats: how many ok, warn, fail, still unchecked
skills-gate market new --days 7    # what arrived or changed this week, validated
skills-gate market show anthropics/skills:pdf    # the verdict and every reason
skills-gate market validate owner/repo:skill     # check one now
skills-gate search "pdf forms" --market          # ranked from the catalog, failures hidden
```

`add` checks the catalog too: a skill that failed validation needs `--allow-risky`, and every
install still runs the full scan over all its files.

## Compared

skills-gate started from [xingkongliang/skills-manager](https://github.com/xingkongliang/skills-manager)
(MIT): a central library deployed into many agents through a desktop app. It keeps the library and
inverts the default. Nothing loads until a task needs it.

| | skills-gate | skills-manager | `gh skill` |
|---|---|---|---|
| Default | everything banked, one gate visible | deploy chosen skills per agent | install into agent folders |
| Picks skills for a prompt | yes, prompt hook + `suggest` | not listed | no such command |
| Retires unused skills | from usage in 4 harnesses' logs | not listed | no such command |
| Marketplace | local catalog of 20k skills, validated nightly | browse skills.sh | `search` (GitHub code search) |
| Scan before install | yes, blocks high findings | not listed | `preview` to read first |
| Updates | nightly, applied only after a local model passes the diff; held otherwise; `rollback` | scheduled check, optional auto-apply without a content review | `update` |
| Skills installed by other tools | upstream recovered from the `npx skills` lock file | `adopt` | not listed |
| Multi-machine | git push / pull, merge per skill | git backup and sync | not listed |
| Interface | CLI, hook, MCP | desktop app + CLI | CLI |
| Agents | 33 known, any folder | 56 built in | Copilot, Claude Code, Cursor, Codex, Gemini CLI, Antigravity |

Pick skills-manager for a GUI and the widest agent list. Pick skills-gate when context cost,
choosing the right skill, and knowing what changed in a skill before your agent follows it matter
more than seeing every skill at once. They can share a machine:
`skills-gate adopt <its library folder>` banks its library.

## Commands

| Command | What it does |
|---|---|
| `init` | Create the home, config and database; link the gate into every harness folder found |
| `gate [--dry-run]` / `ungate` | Move every skill behind the gate, keeping the always-on set / put it all back |
| `suggest "<task>" [--all] [--json]` | The banked skills that fit, ranked; `--json` is an object with `suggestions`, `skipped_for_budget` and `budget`; `--hook` for prompt hooks |
| `orchestrate "<task>" [--profile P] [--limit N] [--budget N] [--level L0\|L1\|L2] [--json] [--explain]` | A precise expert profile: domains, skills, gaps, verification; L0, L1 or L2 sets how much detail enters the profile; abstains when the task is unclear |
| `task "<task>" [--dry-run] [--yes] [--project P] [--global] [--live]` | One task end to end: profile, bank skills, relevant market gaps, then install and deploy after approval |
| `provision <skills> [--agents A,B] [--project P] [--global] [--dry-run]` | Deploy a set of skills to agent folders and/or a project; writes the manifest |
| `deploy` / `undeploy <skills> [--agents A,B] [--project P]` | Link or unlink skills and track each deployment's live or missing state |
| `context [--project P] [--global] [--budget N] [--json]` | Listing and full-body tokens the loaded skills cost, against `context_budget` |
| `preview <skill>` | Read SKILL.md and README.md with the recorded source, without loading it |
| `logs [list \| export] [--days N] [--out PATH]` | Activity log; export writes a zip with CSV and a JSON summary |
| `backup [--out PATH]` / `restore <skill> [--version V] [--list]` | Portable bank zip / put a skill back from a cold copy |
| `import [--path DIR] [--force] [--dry-run]` | Import skills, tags and target records from a skills-manager home; read-only on its DB |
| `profile list` / `profile show NAME [--level L0\|L1\|L2]` | The 33 profile templates, or one composed from the current bank |
| `capability list \| show SKILL \| set SKILL CAPS... \| clear SKILL \| rebuild` | Inspect or override the capabilities the orchestrator uses |
| `tools list \| show NAME \| check [NAMES] \| plan TASK \| register NAME` | The tool registry: 106 tools with capabilities, platform, risk, install hint and PATH check; `plan` recommends tools for a task and never installs |
| `know add \| search \| show \| list \| verify \| stale \| retire \| promote` | Technical knowledge with provenance and confidence; `promote` writes a draft skill for review, never a bank entry |
| `computer-use plan \| verify` | Select the most reliable interface for a GUI task, then verify before/after screenshots, a state dump and the expected result before claiming success |
| `curated list \| show \| adopt \| install` | Curated security, electronics and embedded sources; `adopt` records a knowledge note, `install` uses the normal vetting after `--yes` |
| `outcome <skill> pass\|fail [--note TEXT]` | Record whether a selected skill helped; outcomes, not load counts, drive quality |
| `trust [skills] [--json]` | Persistent trust record: publisher, source, commit, hash, review state, approved hosts, outcomes |
| `duplicates [--threshold F]` / `gaps` | Near-duplicate skills, and capabilities the bank repeatedly cannot cover |
| `hook [--write \| --remove]` | Print, install or remove the Claude Code prompt hook |
| `use <skill>` | Print a skill's playbook into the session |
| `seen <paths or names> --via <harness>` | Count loads a harness reports itself (the HADAL drop-in calls it) |
| `on` / `off <skills> [--lane L] [--preset P] [--global] [--save] [--commit]` | Link skills into a project or every harness; `--commit` stages project links instead of excluding them |
| `search <words> [--market] [--live] [--offline]` | Search the bank, the validated catalog, or the marketplaces live |
| `market [refresh \| new \| show \| validate \| stats]` | The marketplace catalog: gather, validate, browse |
| `add <folder \| .zip \| .skill \| git-url \| owner/repo[/path][:skill][@ref]>` | Install: scan, ask, bank. `--yes`, `--allow-risky`, `--only`, `--link`, `--lane` |
| `adopt <folders>` | Bank every skill already sitting in existing folders |
| `scan <skill \| folder>` / `audit` | Install checks on one skill / on the whole bank |
| `net [list \| allow \| revoke \| hosts]` | Which skills call out, and what you approved |
| `review <skills \| --all \| --changed> [--static]` | Vet bank skills again: scan, egress, reviewer |
| `quarantine [list \| show \| release \| rm]` | Skills and updates held back by vetting; `show` prints the reasons and the diff |
| `outdated` / `diff <skill>` / `update <skills \| --all>` | Upstream changes, read them, take them |
| `rollback <skill>` | Restore the copy from before the last update and skip that version |
| `project show \| save \| sync` | The project's `.skills-gate.json` |
| `preset list \| show \| save \| add \| rm` | Named skill sets |
| `remote <url>` / `push` / `pull [--theirs \| --mine]` | Sync the bank through git |
| `join <url> [--all]` / `peers` | Make this machine a peer of a bank / every peer and whether this one is in step |
| `agents [add \| remove \| ignore] <name>` | Known harnesses and which ones are gated; `ignore` hides one for good |
| `lane [name]` / `set-lane <lane> <skills>` | Read or change the lanes |
| `pin` / `unpin` / `remove <skills>` | Exempt from pruning / move to cold storage |
| `tidy [--fix] [--dry-run] [--no-updates]` | The nightly pass, updates included; `--fix` re-gates leaks |
| `harvest [--reset]` | Count skill loads from session logs now; `--reset` recounts everything |
| `stats [--days N]` / `bench <file> [--orchestrate] [--technical]` | Usage, trust events and suggestion hit rate / ranking and profile metrics, or the built-in Phase II technical benchmark |
| `status` / `doctor` / `show <skill>` | Inspect |
| `distill [run \| list \| show \| accept \| reject] [NAME]` | Turn workflows you repeat across projects into skill drafts; accept one into the bank |
| `mcp` / `timer` / `reindex` | MCP server / install the nightly timer / re-read every skill |

## Phase II: technical expertise, tools and knowledge

The orchestrator now covers 313 capabilities in 22 domains, including cybersecurity, low-level systems,
electronics, embedded systems, hardware reverse engineering, systems engineering and computer use. The
taxonomy and the tool registry load only when a command needs them; the gate skill is unchanged.

A profile now carries an execution sequence, the required and optional skills, the proof its discipline
needs from a verification profile, and the tools that can do the work. `tools` checks with PATH only and
never installs. `know` keeps a secret scan on every note. `curated` holds 16 verified references; only
the Trail of Bits skills collection installs, and only after `--yes` and normal vetting. `computer-use`
selects an interface and checks evidence; it does not drive the GUI.

```bash
skills-gate orchestrate "reverse engineer this embedded network device firmware"
skills-gate tools plan "review this PCB layout"
skills-gate know add "i2c pull-up" "4.7k on SDA and SCL at 3.3V" --source <url>
skills-gate computer-use plan "fill the export form in the desktop app"
skills-gate curated adopt esp-idf
```

Measured on a 12-skill fixture bank and 13 technical cases:

| metric | Phase I (39942ce) | Phase II |
|---|---|---|
| scenario classification | 0.333 | 1.000 |
| capability recall | 0.278 | 1.000 |
| profile selection | 0.250 | 1.000 |
| verification coverage | 0.167 | 1.000 |
| expected skill in top 3 | 0.000 | 1.000 |
| average profile | 0 tokens (no profile) | 619 tokens |
| average latency | 198 ms | 263 ms |

The fixture bank is shaped for Phase II, so the table shows the coverage gap between the two taxonomies,
not a general accuracy claim. `bench --technical` measures the current bank; `bench/phase2_compare.py`
reproduces the comparison against the Phase I commit.

## Config

`~/.skills-gate/config.json`. Keys you leave out keep their defaults; set a harness folder to `""`
to leave it alone.

```json
{
  "always_on": ["find-docs"],
  "prune_days": 14,
  "context_budget": 2000,
  "cold_days": 120,
  "task_cold_days": 30,
  "auto_pin": {"enabled": true, "uses": 5, "projects": 2, "days": 30},
  "harness_dirs": {"claude": "~/.claude/skills", "agents": "~/.agents/skills"},
  "project_dirs": [".agents/skills", ".claude/skills"],
  "usage_sources": {"claude": "~/.claude/projects", "codex": "~/.codex/sessions"},
  "ref_roots": ["~/dotfiles/agents/prompts"],
  "marketplace": ["skills.sh", "gh-skill"],
  "market": {"sources": ["skills.sh"], "repos": ["my-org/agent-skills"], "budget": 400, "revalidate_days": 14},
  "suggest": {"limit": 3, "min_score": 7.0, "ratio": 0.55},
  "orchestrate": {"max_skills": 5, "min_coverage": 0.60, "budget": 24000, "profile_tokens": 1400,
                  "rerank": "off", "endpoint": "http://127.0.0.1:8080/v1", "model": ""},
  "trust": {"egress": "deny", "allow_hosts": [], "review_cmd": "", "review_timeout": 600,
            "review_pending": "block", "nightly_review": 20},
  "distill": {"days": 14, "every_days": 7, "min_sessions": 5, "min_projects": 2, "max_drafts": 3,
              "draft_cmd": "skills-gate-draft", "ignore": ["^kubectl get"]},
  "update": {"nightly": "auto", "max_reviews": 10},
  "lockfiles": ["~/.agents/.skill-lock.json"],
  "notify_cmd": "notify-send skills-gate"
}
```

`min_score` fits a bank of about 150 skills; skills-gate scales it down for smaller banks. Raise it
if suggestions feel noisy, and check the effect with `bench`.

`orchestrate.rerank` is `off` by default. Set it to `local` to send a short candidate list to an
OpenAI-compatible endpoint after the rule-based selection; the endpoint must be loopback or tailnet
unless `allow_remote` is true. Only names, short descriptions and capability labels are sent. A
timeout, a bad reply or an unreachable model leaves the rule-based order in place. `max_skills` caps
the panel, `min_coverage` sets the early stop, and `profile_tokens` trims detail from the printed
profile before it can grow.

`trust.egress` is `deny` (default), `warn` or `allow`. `allow_hosts` applies to every skill; the
per-skill approvals live in the database and travel with `push` / `pull`. `review_cmd` gets the
skill folder plus its name and answers one JSON line; the bundled `skills-gate-review` (llama-swap
on this box by default) is the usual value.

`distill.every_days` set to `0` turns the weekly mining off. `ignore` takes regexes matched
against a candidate's command shapes. `draft_cmd` gets the candidate as JSON on stdin and prints
a SKILL.md; the bundled `skills-gate-draft` reads `SKILLS_GATE_LLM_URL` and
`SKILLS_GATE_DRAFT_MODEL` (default `agent`).

`update.nightly` is `auto` (apply what passes, hold the rest), `hold`, `check` or `off`. The
reviewer gets `SKILLS_GATE_DIFF`, a file with the change against the installed copy; a reviewer
command that ignores it still works and judges the whole new version. `lockfiles` lists other
installers' lock files to take sources from; set it to `[]` to ignore them. `notify_cmd` gets one
argument and runs at most once per tidy.

## Layout

```
~/.skills-gate/
  config.json        harness folders, always-on skills, sources, thresholds
  gate.db            registry: skills, lanes, usage, toggles, references, presets, events,
                     capabilities, tools, knowledge, the catalog
  bank/<skill>/      every skill (copies, or links to their source)
  cold/<skill>/      removed, pruned and replaced skills; <skill>.pre-update-* copies feed `rollback`
  gated/             what `gate` moved, for `ungate`
  lanes/<lane>.md    one line per skill, read by `skills-gate lane`
  skill/skills-gate/ the gate skill, linked into every harness folder
  sync/              the git export `push` and `pull` work through
  drafts/            skill drafts `distill` mined from your sessions, waiting for accept or reject
  conflicts/<skill>/ the other machine's copy after a conflict
```

Set `SKILLS_GATE_HOME` to keep it somewhere else.

## Privacy

Everything stays on your machine except what you ask for: `market refresh` downloads the skills.sh
sitemaps and reads public repos from GitHub (no query of yours leaves), `search --market --live`
sends the query to skills.sh and GitHub, `add`, `outdated` and the nightly update check talk to the
git hosts your skills came from, and `push` sends your bank to the remote you set. Use a private repo
for that remote. `tools check`, `know` and `bench --technical` stay local.

## Tests

```bash
python3 -m unittest discover -s tests
```

115 end-to-end tests run the CLI in a throwaway home with fake harness folders, local git repos as
upstreams, a bare repo as the sync remote, and a faked GitHub for the catalog. CI runs them on Python
3.9 and 3.13.

## License

MIT
