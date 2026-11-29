#!/usr/bin/env python3
"""Reproduce the Phase II benchmark against the Phase I binary.

The fixture bank and the cases live in this repository. The Phase I binary is read from
`git show 39942ce:bin/skills-gate`; no network and no model call. Run from the repo root:

    python3 bench/phase2_compare.py
"""
from __future__ import annotations

import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURRENT = ROOT / "bin" / "skills-gate"
PHASE1_COMMIT = "39942ce"

SKILLS = {
    "binary-triage": ("Triage a suspicious Windows executable with static and dynamic analysis.",
                      "malware-analysis static-analysis dynamic-analysis reverse-engineering windows-internals"),
    "appsec-reviewer": ("Review a web API against OWASP, authorization and secure SDLC requirements.",
                        "application-security secure-sdlc security-review api-security access-control"),
    "detection-writer": ("Write and test Sigma and YARA detection rules against real telemetry.",
                         "detection-engineering yara-sigma yara-rules log-analysis"),
    "firmware-re": ("Extract and reverse engineer embedded firmware and reconstruct its protocol.",
                    "firmware-analysis firmware-extraction reverse-engineering protocol-reconstruction"),
    "pcb-reviewer": ("Review PCB layout, schematic and fabrication output for manufacturing problems.",
                     "pcb-design pcb-layout schematic-design drc signal-integrity gerber"),
    "board-repair": ("Diagnose a dead board, measure power rails and repair the fault.",
                     "board-repair power-rail-diagnostics electrical-measurement microsoldering"),
    "i2c-debug": ("Debug I2C and SPI buses with a logic analyzer and an oscilloscope.",
                  "i2c spi logic-analyzer embedded-debugging peripheral-drivers"),
    "gui-operator": ("Operate a desktop application and verify each state change from the screen.",
                     "gui-automation state-verification visual-inspection window-management"),
    "kernel-dev": ("Write and debug kernel drivers and system call paths in C.",
                   "kernel-development syscalls c-programming debugging memory-management"),
    "fpga-dev": ("Design FPGA RTL, simulate the testbench and close timing.",
                 "fpga digital-hardware verilog timing-analysis hardware-verification"),
    "mobile-re": ("Research the Android boot chain and extract firmware from an authorized device.",
                  "android-platform mobile-hardware secure-boot firmware-extraction"),
    "perf-hunter": ("Find a performance bottleneck with a profile and prove the change with a baseline.",
                    "performance-engineering profiling benchmarking"),
}


def make_bank(source: Path):
    for name, (desc, caps) in SKILLS.items():
        d = source / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: \"{desc}\"\ncapabilities: {', '.join(caps.split())}\n---\n\n"
            f"# {name}\n\n## Procedure\n\nDo the work and keep the evidence.\n")


def run(binary: Path, argv: list[str], home: Path, env_extra=None):
    env = {k: v for k, v in os.environ.items()}
    env.update({"HOME": str(home), "SKILLS_GATE_HOME": str(home / ".skills-gate")})
    env.update(env_extra or {})
    return subprocess.run([sys.executable, str(binary), *argv], capture_output=True, text=True, env=env)


def prep(binary: Path, home: Path, source: Path):
    home.mkdir(parents=True, exist_ok=True)
    for argv in (["init"], ["add", str(source)]):
        r = run(binary, argv, home)
        if r.returncode != 0:
            raise SystemExit(f"{binary.name} {' '.join(argv)} failed: {r.stdout}\n{r.stderr}")


def metrics(binary: Path, home: Path, cases: list[dict]) -> dict:
    totals = {k: 0.0 for k in ("scenario", "caps", "profiles", "verify", "skills")}
    counts = {k: 0 for k in totals}
    tokens, latency = [], []
    for case in cases:
        if case.get("abstain"):
            continue
        t0 = time.perf_counter()
        r = run(binary, ["orchestrate", case["prompt"], "--json"], home)
        latency.append((time.perf_counter() - t0) * 1000)
        if r.returncode != 0:
            raise SystemExit(f"{binary} failed on {case['prompt']!r}: {r.stderr}")
        d = json.loads(r.stdout)
        a = d.get("analysis") or {}
        picked = [x["name"] for x in d.get("selected") or []]
        got_scen = [s["id"] for s in a.get("scenarios") or []]
        totals["scenario"] += case["scenario"] in got_scen
        counts["scenario"] += 1
        req = {x["cap"] for x in a.get("requirements") or []}
        totals["caps"] += len(set(case["caps"]) & req) / len(case["caps"])
        counts["caps"] += 1
        got_prof = {p["id"] for p in a.get("profiles") or []}
        totals["profiles"] += bool(set(case["profiles"]) & got_prof)
        counts["profiles"] += 1
        text = " ".join(a.get("verification") or []).lower()
        totals["verify"] += sum(1 for v in case["verify"] if v.lower() in text) / len(case["verify"])
        counts["verify"] += 1
        totals["skills"] += bool(set(case["skills"]) & set(picked[:3]))
        counts["skills"] += 1
        tokens.append(d.get("profile_tokens") or 0)
    return {k: round(totals[k] / max(1, counts[k]), 3) for k in totals} | {
        "avg_profile_tokens": round(sum(tokens) / max(1, len(tokens)), 1),
        "avg_latency_ms": round(sum(latency) / max(1, len(latency)), 1),
        "cases": len([c for c in cases if not c.get("abstain")]),
    }


def main():
    cases = runpy.run_path(str(CURRENT), run_name="sg-bench")["TECH_CASES"]
    td = Path(tempfile.mkdtemp(prefix="sg-phase2-"))
    source = td / "fixture-bank"
    make_bank(source)
    phase1 = td / "skills-gate-phase1"
    phase1.write_text(subprocess.run(["git", "show", f"{PHASE1_COMMIT}:bin/skills-gate"],
                                     cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    phase1.chmod(0o755)
    prep(CURRENT, td / "home-current", source)
    prep(phase1, td / "home-old", source)
    current = metrics(CURRENT, td / "home-current", cases)
    old = metrics(phase1, td / "home-old", cases)
    out = {"phase1": old, "phase2": current, "cases": len(cases),
           "fixture_skills": len(SKILLS), "phase1_commit": PHASE1_COMMIT}
    print(json.dumps(out, indent=1))
    shutil.rmtree(td, ignore_errors=True)


if __name__ == "__main__":
    main()
