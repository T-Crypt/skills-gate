# Phase II status

Date: 2026-11-28. Version: 0.9.0. Base: 0.8.0 (commit 39942ce).

This is the Phase II work in progress. It extends the existing orchestrator. It does not rebuild Phase I.

## Done

### Technical taxonomy

- 313 capabilities, 22 domains, 43 task scenarios, 33 expert profiles and 22 verification profiles.
- New domains: `electronics`, `embedded`, `hardware`, `computer-use`, `systems` and `low-level`.
- Cybersecurity coverage now includes API security, authentication, access control, injection, XSS, SSRF,
  CSRF, deserialization, memory corruption, business logic, secure code review, dependency and supply chain,
  web, API and network testing, AD, cloud, privilege escalation, exploit validation, post-exploitation,
  PE, ELF and Mach-O analysis, disassembly, decompilation, API tracing, injection, persistence, behavioral
  analysis, memory forensics, YARA rules, malware classification, SOC, EDR, directory services, federation,
  conditional access, PAM, certificate services, M365, Google Workspace, JumpCloud, CVE and patch research.
- Electronics and hardware cover circuit analysis, analog, digital, power, signal integrity, schematic, PCB
  layout, high speed, differential pairs, impedance, ground, PDN, EMI/EMC, DRC, fabrication, BOM, Gerber,
  mechanical design, microsoldering, BGA and QFN rework, board repair, power rails, component ID, pinout,
  board tracing, substitution, flash, JTAG and SWD, logic analysis, firmware extraction, FPGA, Verilog,
  SystemVerilog, VHDL, timing, logic synthesis and hardware verification.
- Embedded systems cover MCUs, embedded C and Rust, RTOS, bootloaders, HAL and drivers, DMA, interrupts,
  power management, device trees, embedded debugging, CAN, LIN, BLE, Bluetooth Classic, Wi-Fi, NFC, RFID,
  Zigbee, Thread, Matter, LoRaWAN, USB, UART, SPI, I2C and Ethernet.
- Hardware reverse engineering and mobile cover PCB reconnaissance, signal tracing, pin mapping, bus
  identification, boot sequence, protocol reconstruction, hardware documentation, reproduction, Android,
  ADB, fastboot, Qualcomm, MediaTek, eMMC, UFS, secure boot, Apple hardware and device diagnostics.
- Computer use covers interface selection, GUI and browser automation, screenshots and OCR, UI elements,
  forms, windows, remote desktop, state verification, error recovery and workflow execution.
- Systems and low-level cover requirements, V&V, interface control, failure analysis, fault tolerance,
  safety-critical work, C, C++, Rust, assembly, ABI, compilers, linkers, syscalls, kernel work, allocators,
  CPU architecture, SIMD and GPU programming.

### Composition

- A scenario's own expert list now leads the profile. Complex tasks can carry three experts.
- Profiles show an execution sequence with one checkpoint per phase.
- Skills are marked required or optional. The load plan separate now from later.
- Verification profiles name the proof and the evidence for the task's disciplines.
- Task analysis is more precise: bare "reproduce", "extract" and "driver" no longer trigger bug-fix,
  refactoring and GPU work. FPGA tasks no longer drag in video production.

### Tool registry

- 106 tools with domain, capabilities, purpose, commands, platform, risk, network reach and a check method.
- Commands: `tools list`, `tools show NAME`, `tools check [NAMES]`, `tools plan "<task>"`,
  `tools register NAME --command CMD --caps ...` and `tools unregister NAME`.
- Availability uses `shutil.which` and file existence only. No tool is executed by a profile or by check.
- `tools plan` is OS aware, filters by primary capability, and never installs anything.
- A profile lists up to five relevant tools with available or missing state and an install hint.

### Context

- The gate template is unchanged. No capability or tool text was added to it.
- Taxonomy and tool metadata load only when `orchestrate`, `profile` or `tools` runs.
- The profile budget stays at 1,400 tokens. A firmware reproduction probe produced a 705-token profile.
- Tools are checked lazily for the selected candidates, not for the whole registry.

## Checks run

- `python3 -m unittest discover -s tests`: 106 tests pass in 119.98 s.
- Taxonomy integrity script: every capability, scenario, profile and tool capability id resolves.
- Manual: `tools plan` for firmware, PCB and computer-use tasks; `tools register` and `tools check`;
  `orchestrate --json` on a temporary bank. All returned the expected fields.

## Still pending

1. Tests for the new `tools` commands, taxonomy integrity, verification profiles and execution sequence.
   The existing 106 tests predate these additions.
2. The Phase II technical benchmark. No fixture bank, scoring table or Phase I comparison exists yet.
3. The knowledge layer. The additive `knowledge` table exists, but no `know` commands and no promotion flow.
4. Upstream skill discovery. No curated security, electronics or embedded collections were imported.
5. Computer use stops at vocabulary and profiles. No runtime computer-use integration or execution loop.
6. Mobile and iPhone hardware work is vocabulary only. No validated procedures were imported.
7. README, AUDIT.md and VISION.md do not describe the Phase II commands yet.
8. The live bank needs `skills-gate capability rebuild` and `reindex`; both happen automatically on the next
   orchestrate, but the live gate file is not regenerated by this change.
9. No push and no pull request. The work is in the local checkout only.
10. The gate does not mention `tools` or `know`. This is deliberate until the overhead is measured in use.

## User-visible changes to watch

- `orchestrate` output now includes Execution sequence, Proof required and Tools, so it is longer.
- Some old tasks now select different scenarios and profiles. The new scenario priority table is the cause.
  Firmware, PCB, board bring-up, component, FPGA, computer-use and kernel prompts are new. Bug-fix,
  refactoring, stakeholder communication and GPU detection are narrower.
- `VERSION` is 0.9.0 and `CAPS_VERSION` is 13, so the capability index rebuilds once on the next run.
