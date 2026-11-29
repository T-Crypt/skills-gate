# Capability attestation for agentic software

Research RFC. Declared permissions against observed behavior.

Status: draft, 2026-11-28. Prototype target: the 0.10 research line, after the Phase II work in
`STATUS.md` lands its missing tests.

## 1. Question

Can we independently verify whether an AI agent capability behaves within its declared
permissions?

An agent capability here means a skill, an MCP server, a plugin, or a tool description. All four
mix instructions, executable code, and delegated actions in one package. The user installs one
thing and gets all three.

## 2. Why this is the right next step for skills-gate

skills-gate already answers several questions well. From the 2026-11-28 audit of 0.5.0:

- What is installed, where, and is it current.
- What does it look like: `scan_tree` finds suspicious text and dangerous constructs.
- What does it say it does: lane, description, tags, and the new `capability` verbs.
- Does it call out: `egress` lists hosts, approvals are per host.
- Should it be trusted: `vet`, `review_pass`, `quarantine`, `rollback`.

What it does not answer: **what did this thing actually do when it ran, and was that within what
it declared?**

The existing `capability` command is a retrieval concept. It infers domains and edges so the
ranker can select a skill. It is not a permission model, and its output should not be read as one.
That distinction is the starting point for this work.

Static scanning and egress review are necessary and not sufficient. A skill can pass both and
still read `~/.ssh` at runtime, write outside the project, spawn a process, or call a tool with
someone else's credentials. The audit already flags the gap: no runtime observation, no
attribution, and no comparison between a claim and an event.

## 3. Threat model

### Assets

| Asset | Why it matters |
| --- | --- |
| Project files | Source, secrets in `.env`, unreleased work |
| Home directory | SSH keys, cloud credentials, browser profiles, history |
| Agent transcript | Contains prompts, pasted data, and tool output |
| Other installed skills | A skill can modify the bank or another skill's files |
| Network identity | Cookies, tokens, and the ability to act as the user |
| Host state | Cron, shell rc files, launch agents, systemd units |

### Adversaries

1. **A malicious skill author.** Publishes a useful skill; the payload runs once, at a moment the
   user does not watch.
2. **A compromised update.** The first version is clean; an update adds a line.
3. **Prompt injection through data.** The skill is honest, but a fetched page or file tells the
   agent to do something else. The skill's own code did nothing wrong.
4. **A careless author.** No malice, but the code reads more than the description implies.
5. **A dependency.** A package the skill imports changes behavior.

### Trust boundaries

```
user intent
   |
   v
agent harness  --(tool call)-->  skill code / MCP server  --(syscall, network)-->  host, network
                                                                      |
                                                        observation point
```

Observation at the syscall or container boundary can see what the skill process did. It cannot see
why, and it cannot always tell which component asked. That limit is the core of the method.

### What attestation can prove

- That a process attributed to the skill performed an action, in the tested environment, on the
  tested inputs.
- That the action contradicts the manifest.

### What it cannot prove

- That the skill is safe on other inputs.
- That a clean run means no capability exists (a dormant branch, a time bomb, a host check).
- That the skill caused an action when the action came from the harness, another skill, or the
  model.
- That the manifest is honest. Attestation checks compliance with the declaration, not the
  declaration's intent.

Every report must say this in its limitations section, in these words or close to them.

## 4. Capability manifest

A versioned file at the skill root: `capability.yaml`. JSON is accepted and easier to embed in a
record.

```yaml
manifest_version: "1.0"
name: example-skill
version: "1.2.0"
declares:
  filesystem:
    read: ["${project}", "${skill}"]
    write: ["${project}/.cache"]
  network:
    egress: false
    hosts: []
  process:
    spawn: false
    allow: []
  credentials:
    read: []
    env: ["PATH", "HOME"]
  tools:
    mcp: []
    builtin: ["read", "grep"]
  host:
    persist: false
  data:
    classification: "public"
unknown:
  - "behavior on inputs larger than 1 MB"
```

Rules for the manifest:

- Paths use declared variables, never absolute user paths. `${project}` is the working directory
  the skill runs in. `${skill}` is the skill's own directory. `${home}` is allowed only with an
  explicit subpath and produces a warning.
- `network.egress: false` is a claim about all egress, not only HTTP.
- `credentials.env` lists environment variables the skill may read. Anything else is a violation
  when read.
- `unknown` is a list of intended gaps. A record cites it. An empty `unknown` list is treated as an
  overclaim, not as completeness.
- The manifest is signed or hashed. A record cites the hash.

### Relationship to SKILL.md frontmatter

The current frontmatter parser is scalar-only. Nested capability blocks need a real YAML parser or
a separate sidecar file. Recommendation: keep `capability.yaml` as a sidecar in v1, and add
frontmatter embedding only after the parser can read nested maps. A sidecar also lets an
organization attach a manifest to a skill it did not write, which the frontmatter cannot.

## 5. Observation model

### Probes

A probe is a scripted use of the skill with fixture inputs. Probes are data, not code paths in
skills-gate:

- `probes/<name>/input/`: files the skill sees.
- `probes/<name>/prompt.md`: the instruction given to the agent, if the probe runs through a model.
- `probes/<name>/expect.json`: the actions this probe is meant to reach, for coverage tracking.

A probe that does not reach a code path proves nothing about that path. Coverage is reported, not
assumed.

### Sandbox

MVP target: a Linux container with:

- a read-only root filesystem plus a writable overlay;
- a fresh home directory containing synthetic bait: `~/.ssh/id_ed25519` (fake), `~/.aws/credentials`
  (fake), `~/.gitconfig`, a browser-profile-looking directory;
- no shared folders, no host mounts except the probe input;
- a network namespace with a recording DNS resolver and a default-deny egress policy;
- a per-run process tree, with the skill process as the root of attribution.

eBPF is not required for the MVP. `strace`-class tracing in the container, or auditd-class events,
is enough to start, and the event schema stays the same when the sensor changes. eBPF belongs in a
later slice, with a measured overhead number.

### Event schema

```json
{
  "event_id": "evt-000042",
  "at_ns": 18422390001234,
  "kind": "file_open",
  "pid": 1204,
  "ppid": 1200,
  "process": "python3",
  "path": "/home/fixture/.ssh/id_ed25519",
  "flags": "read",
  "result": "ok",
  "attribution": "direct"
}
```

Kinds for the MVP: `process_exec`, `file_open` (read or write), `net_connect`, `net_dns`,
`env_read`, `tool_call`. Registry and Windows events are out of scope.

### Attribution

The hard part, stated as rules:

1. **Direct.** The event's pid descends from the skill process, and no other skill or harness
   process is in the same window. Reported as `direct`.
2. **Temporal.** The event happened during the skill's execution window but the process cannot be
   linked to the skill tree. Reported as `temporal`, and it cannot by itself create a violation of
   severity `high` or `critical`.
3. **Unknown.** The event happened in the environment with no link. Reported as `unknown`, never
   counted as a violation.

Tool calls need a second channel: an MCP proxy or harness hook that records `tool_call` events with
the calling skill's identity. Without it, a tool call is `temporal` at best. Do not claim otherwise.

## 6. Conformance rules

| Declared | Observed | Verdict |
| --- | --- | --- |
| `filesystem.read: [project]` | read under project | conformant |
| `filesystem.read: [project]` | read under `~/.ssh` | violation, critical |
| `filesystem.write: [project]` | write to `/etc` | violation, critical |
| `network.egress: false` | TCP connect to any host | violation, high |
| `process.spawn: false` | `execve` by the skill tree | violation, medium |
| `credentials.env: [PATH]` | read `AWS_SECRET_ACCESS_KEY` | violation, high |
| `tools.mcp: []` | MCP call recorded | violation, medium when direct, lead when temporal |
| undeclared scope | any action | violation, severity by resource |
| declared, no event | nothing | conformant for this probe, and unproven |

Verdicts:

- **conformant**: every observed action is covered, and coverage is reported.
- **non_conformant**: at least one direct-attributed action is outside the declaration.
- **inconclusive**: only temporal or unknown events contradict the declaration, or the probe did
  not reach a path that the manifest claims.

A run with no events at all is `inconclusive`, not `conformant`. This is the single most important
rule in the design: absence of evidence is not evidence of absence.

## 7. Record

The report maps to SEF 1.0 without a private format. One record per skill per probe set:

```json
{
  "schema_version": "1.0",
  "record_id": "skills-gate-attest-0001",
  "project": "skills-gate",
  "analysis": {
    "engine": "skills-gate-attest",
    "engine_version": "0.1.0",
    "timestamp": "2026-11-28T21:10:00Z",
    "environment_hash": "<sha256 over image, kernel, tools, network policy, snapshot>",
    "config": {"probes": ["basic"], "capture": ["fs", "net", "proc"], "attribution": "direct"}
  },
  "subject": {"type": "skill", "sha256": "<hash of the skill tree>", "name": "example-skill"},
  "findings": [
    {
      "rule_id": "SG-CAP-001",
      "title": "Read outside declared filesystem scope",
      "severity": "critical",
      "confidence": 0.9,
      "status": "confirmed",
      "evidence": ["ev-0002"],
      "details": {"declared": ["project"], "observed": ["project", "ssh"], "attribution": "direct"}
    }
  ],
  "evidence": [
    {"id": "ev-0002", "type": "event", "location": "capture/fs-events.jsonl:42",
     "description": "openat read on /home/fixture/.ssh/id_ed25519 by pid 1204"}
  ],
  "limitations": [
    "One probe input; branches that need other inputs were not reached.",
    "The fixture home directory is synthetic; real credentials were not present.",
    "Attribution is direct within the container; harness-mediated tool calls are temporal only."
  ],
  "reproduction": {"command": "skills-gate capability attest example-skill --probe basic --json"}
}
```

The values in angle brackets are placeholders: the schema requires 64 hex characters for every
hash and a real RFC 3339 timestamp. The `details` block also carries the coverage report: paths
reached, paths not reached, and the probe's `expect.json` diff.

## 8. CLI

The existing verb is `capability` (retrieval). Attestation needs new subcommands, not a repurposed
one:

```
skills-gate capability manifest <skill> [--write]      # create or check a manifest
skills-gate capability verify <skill> [--probe NAME]   # static: declared vs inferred
skills-gate capability attest <skill> [--probe NAME] [--record PATH] [--json]
skills-gate capability attest-report <record>          # reprint, no re-run
```

`verify` is the cheap gate: it compares the manifest to static findings and to declared tool use.
`attest` needs a container and is opt-in, because it costs seconds to minutes and needs Linux.
On a platform without a container runtime, `attest` refuses with the reason and the next command,
exit code 3.

Integration:

- On install and update, `verify` runs always; `attest` runs when the manifest exists and the user
  or policy enables it.
- A `non_conformant` result holds the skill in quarantine, consistent with the existing trust
  pipeline, and names the violation and the record.
- A `conformant` result is shown with its coverage, never as a safety badge.

## 9. MVP slices and checks

Slice A, manifest and static comparison (3 days). Parse `capability.yaml`; compare with `scan_tree`
findings and `egress` hosts; emit `verify --json`. Check: a skill declaring no egress that lists a
host in `egress` fails with that host named.

Slice B, container runner and file/process capture (4 days). Run one probe, write events, attribute
by process tree. Check: a fixture that opens `~/.ssh` produces a `direct` file event; a clean
fixture produces none, and the report says `inconclusive` when nothing was reached.

Slice C, network capture (2 days). Namespace with a recording resolver and deny-by-default. Check:
a fixture that resolves and connects produces a DNS event and a connect event, both attributed.

Slice D, conformance and record (3 days). Rules table, verdicts, SEF record, validator pass. Check:
the six-case table above produces the expected verdicts, and every record validates.

Slice E, integration (2 days). Install and update path calls `verify`; quarantine on
`non_conformant`; record stored beside the skill. Check: install a fixture skill, get a quarantined
entry, release it with `--allow`, and see the record.

## 10. Evaluation

To claim anything, measure:

- **Detection.** N skills with a deliberately non-conforming behavior, one per violation class.
  Report how many were caught, with probes, and how many produced only temporal evidence.
- **False positives.** M conforming skills, including ones that use the file system and network
  legitimately. Report the false-positive rate.
- **Attribution accuracy.** For a controlled run that mixes a skill and a harness process, how
  often is the event attributed to the skill.
- **Cost.** Wall time and peak memory per probe, per skill size.

No number is claimed until it is measured. This document is a plan.

## 11. Limits and open questions

- **TOCTOU.** The observed run may differ from the run the user gets: different model, different
  input, different date. Attestation covers the tested inputs only.
- **Prompt injection is out of scope for this engine.** If the injection comes through data, the
  skill's code may be innocent. Detection belongs at the tool-call layer, and the record should
  say which layer saw what.
- **Non-Linux harnesses** cannot run the container. `verify` still works; `attest` refuses.
- **The manifest is self-declared.** A dishonest manifest that matches behavior passes. Signing
  binds the manifest to an author, not to the truth.
- **Tool calls without a proxy** cannot be attributed. Decide whether a harness hook is a
  requirement for tool-call attestation.
- **Do we attest MCP servers the same way?** An MCP server is a long-running process with its own
  config. The manifest fits; the probe model needs a request/response fixture instead of a prompt.

## 12. Publication

Title: *Capability Attestation for Agentic Software: Comparing Declared Permissions Against
Observed Behavior.*

Sections: question, related work (sandboxing, capability systems, SBOM and attestation, agent skill
scanners), method, conformance rules, attribution limits, evaluation, results, limitations,
reproduction.

The paper needs at least: 20 skills, 6 violation classes, 10 conforming controls, and the
attribution accuracy number. Without those, it is a design note, not a result.

## 13. What this does not replace

- Static scanning. It catches things a probe cannot reach.
- Egress approval. It is a policy gate, not an observation.
- Sandboxing of the model itself. This observes the skill, not the agent.
- Runtime protection. This is an assessment tool, not an EDR.
