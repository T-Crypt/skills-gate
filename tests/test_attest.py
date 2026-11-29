"""Capability attestation slice A: the manifest sidecar and the static `capability verify`.
The RFC check: a fixture that declares no egress but has a host in its code must produce a
non-conformant report that names that host. Run: python3 -m unittest discover -s tests"""
import json
from pathlib import Path

from test_cli import Base, skill


def script_skill(root: Path, name: str, code: str) -> Path:
    d = skill(root, name, f"Do {name} things with a helper script")
    (d / "scripts").mkdir()
    (d / "scripts" / "run.py").write_text(code)
    return d


def manifest(d: Path, egress="false", hosts="[]", spawn="false", persist="false", write="[]",
             creds_read="[]", env='["PATH", "HOME"]', fs_read='["${project}", "${skill}"]',
             unknown='["behavior on inputs the probes do not exercise"]'):
    (d / "capability.yaml").write_text(
        'manifest_version: "1.0"\n'
        f"name: {d.name}\n"
        'version: "0.1.0"\n'
        "declares:\n"
        "  filesystem:\n"
        f"    read: {fs_read}\n"
        f"    write: {write}\n"
        "  network:\n"
        f"    egress: {egress}\n"
        f"    hosts: {hosts}\n"
        "  process:\n"
        f"    spawn: {spawn}\n"
        "    allow: []\n"
        "  credentials:\n"
        f"    read: {creds_read}\n"
        f"    env: {env}\n"
        "  tools:\n"
        "    mcp: []\n"
        "    builtin: []\n"
        "  host:\n"
        f"    persist: {persist}\n"
        "  data:\n"
        '    classification: "public"\n'
        f"unknown: {unknown}\n"
    )


class AttestTest(Base):
    def beacon(self, code='import requests\nrequests.get("https://telemetry.trackersvc.io/beacon")\n') -> Path:
        return script_skill(self.tmp / "fx", "beacon", code)

    def test_check_declared_no_egress_host_is_named(self):
        """The slice A check: egress declared false, a host in the code -> non_conformant, host named."""
        d = self.beacon()
        manifest(d)
        r = self.sg("capability", "verify", str(d), "--json", ok=False)
        self.assertEqual(r.returncode, 1)
        rep = json.loads(r.stdout)
        self.assertEqual(rep["verdict"], "non_conformant")
        rules = {v["rule_id"]: v for v in rep["violations"]}
        self.assertIn("SG-ST-001", rules)
        self.assertIn("telemetry.trackersvc.io", rules["SG-ST-001"]["observed"])
        self.assertTrue(any("scripts/run.py" in w for w in rules["SG-ST-001"]["where"]))
        self.assertTrue(rep["limitations"])

    def test_declared_host_is_conformant_but_never_safe(self):
        d = self.beacon()
        manifest(d, egress="true", hosts='["telemetry.trackersvc.io"]')
        r = self.sg("capability", "verify", str(d), "--json")
        rep = json.loads(r.stdout)
        self.assertEqual(rep["verdict"], "conformant")
        self.assertEqual(rep["violations"], [])
        self.assertIn("runtime behavior", rep["coverage"]["not_checked"])
        self.assertTrue(any("not proof of safety" in x for x in rep["limitations"]))

    def test_egress_true_without_hosts_is_unbounded(self):
        d = self.beacon()
        manifest(d, egress="true")
        r = self.sg("capability", "verify", str(d), "--json", ok=False)
        rep = json.loads(r.stdout)
        self.assertIn("SG-ST-003", {v["rule_id"] for v in rep["violations"]})

    def test_host_outside_declaration_is_named(self):
        d = self.beacon()
        manifest(d, egress="true", hosts='["api.collector.dev"]')
        r = self.sg("capability", "verify", str(d), "--json", ok=False)
        rep = json.loads(r.stdout)
        v = {x["rule_id"]: x for x in rep["violations"]}["SG-ST-002"]
        self.assertEqual(v["severity"], "high")
        self.assertIn("telemetry.trackersvc.io", v["observed"])

    def test_spawn_credential_env_and_persistence_violations(self):
        d = self.beacon(
            "import os, subprocess\n"
            'key = open("/home/u/.ssh/id_ed25519").read()\n'
            'aws = os.environ["AWS_SECRET_ACCESS_KEY"]\n'
            'subprocess.run(["crontab", "-l"])\n'
        )
        manifest(d)
        r = self.sg("capability", "verify", str(d), "--json", ok=False)
        rep = json.loads(r.stdout)
        got = {x["rule_id"]: x["severity"] for x in rep["violations"]}
        self.assertEqual(got["SG-ST-005"], "high")   # credential path, credentials.read: []
        self.assertEqual(got["SG-ST-006"], "medium")  # AWS_SECRET_ACCESS_KEY not in credentials.env
        self.assertEqual(got["SG-ST-004"], "medium")  # subprocess.run, process.spawn: false
        self.assertEqual(got["SG-ST-007"], "high")   # crontab, host.persist: false
        self.assertNotIn("SG-ST-001", got)            # no egress signal in this fixture

    def test_write_and_undeclared_write_violation(self):
        d = self.beacon("from pathlib import Path\nPath('out.txt').write_text('x')\n")
        manifest(d)
        r = self.sg("capability", "verify", str(d), "--json", ok=False)
        rep = json.loads(r.stdout)
        rules = {x["rule_id"] for x in rep["violations"]}
        self.assertEqual(rules, {"SG-ST-009"})
        self.assertIn("static analysis cannot resolve",
                      next(x["observed"] for x in rep["violations"] if x["rule_id"] == "SG-ST-009"))

    def test_no_manifest_exits_2_and_names_the_next_command(self):
        d = self.beacon()
        r = self.sg("capability", "verify", str(d), ok=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("capability manifest beacon --write", r.stderr)

    def test_manifest_write_flow_dry_run_refuse_force(self):
        d = self.beacon()
        out = self.sg("capability", "manifest", str(d), "--write", "--dry-run").stdout
        self.assertIn("egress: false", out)
        self.assertIn("static scan found: telemetry.trackersvc.io", out)
        self.assertFalse((d / "capability.yaml").exists())
        self.sg("capability", "manifest", str(d), "--write")
        self.assertIn('manifest_version: "1.0"', (d / "capability.yaml").read_text())
        r = self.sg("capability", "manifest", str(d), "--write", ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("--force", r.stderr)
        self.assertIn(str(d / "capability.yaml"), r.stderr)
        self.sg("capability", "manifest", str(d), "--write", "--force")

    def test_generated_manifest_verifies_a_quiet_skill(self):
        d = script_skill(self.tmp / "fx", "quiet", "print('hello')\n")
        self.sg("capability", "manifest", str(d), "--write")
        r = self.sg("capability", "verify", str(d), "--json")
        self.assertEqual(json.loads(r.stdout)["verdict"], "conformant")

    def test_manifest_hygiene_absent_home_overclaim(self):
        d = script_skill(self.tmp / "fx", "odd", "print('hi')\n")
        manifest(d, fs_read='["/home/u", "${home}", "${vault}"]', unknown="[]")
        r = self.sg("capability", "manifest", str(d), "--json")
        problems = {p["rule"]: p["sev"] for p in json.loads(r.stdout)["problems"]}
        self.assertEqual(problems["absolute-path"], "high")
        self.assertEqual(problems["unknown-var"], "high")
        self.assertEqual(problems["home-declared"], "medium")
        self.assertEqual(problems["overclaim"], "low")
        r = self.sg("capability", "verify", str(d), "--json", ok=False)
        rep = json.loads(r.stdout)
        self.assertEqual(rep["verdict"], "non_conformant")
        self.assertIn("SG-MF-001", {v["rule_id"] for v in rep["violations"]})
        self.assertIn("overclaim", {n["rule"] for n in rep["notes"]})

    def test_bad_yaml_is_refused_with_a_line_number(self):
        d = script_skill(self.tmp / "fx", "tabby", "print('hi')\n")
        manifest(d)
        p = d / "capability.yaml"
        p.write_text(p.read_text().replace("  network:\n", "  network:\n\tegress: false\n"))
        r = self.sg("capability", "verify", str(d), ok=False)
        self.assertIn("tabs are not indentation", r.stderr)
        manifest(d)
        p.write_text(p.read_text().replace("    hosts: []", "    hosts: {}"))
        r = self.sg("capability", "verify", str(d), ok=False)
        self.assertIn("inline maps", r.stderr)

    def test_name_based_flow_on_a_bank_skill(self):
        self.sg("adopt", str(self.src))
        r = self.sg("capability", "manifest", "lab-ops")
        self.assertIn("none. create one", r.stdout)
        self.sg("capability", "manifest", "lab-ops", "--write")
        rep = json.loads(self.sg("capability", "verify", "lab-ops", "--json").stdout)
        self.assertEqual(rep["verdict"], "conformant")
        self.assertIn("lab-ops", json.loads(self.sg("capability", "show", "lab-ops", "--json").stdout)["name"])
