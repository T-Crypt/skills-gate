"""Capability attestation slice B: the sandbox runner (bwrap + strace) and event parsing.
Parser tests always run. End-to-end sandbox tests run only when bwrap and strace exist and a trivial
sandbox starts; otherwise they skip. Run: python3 -m unittest discover -s tests"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from test_cli import Base, skill

RAW_SAMPLE = """1234  execve("/bin/sh", ["sh", "-c", "cat /run/home/.ssh/id_ed25519"], 0x7ffc /* 12 vars */) = 0
1235  execve("/usr/bin/cat", ["cat",
      "/run/home/.ssh/id_ed25519"], 0x7ffc /* 12 vars */) = 0
1235  openat(AT_FDCWD, "/run/home/.ssh/id_ed25519", O_RDONLY|O_CLOEXEC) = 3
1235  read(3, "skills-gate attest canary", 1024) = 52
1235  +++ exited with 0 +++
1234  --- SIGCHLD {si_signo=SIGCHLD, si_code=CLD_EXITED, si_status=0} ---
1234  +++ exited with 0 +++
"""

RAW_WRITE = """2001  execve("/bin/sh", ["sh", "-c", "echo x > /work/out.txt"], 0x7ffc) = 0
2001  openat(AT_FDCWD, "/work/out.txt", O_WRONLY|O_CREAT|O_TRUNC, 0666) = 3
2002  openat(AT_FDCWD, "/etc/shadow", O_RDONLY) = -1 EACCES (Permission denied)
2002  unlink("/work/tmpfile")            = 0
"""

RAW_DNS = """3001  socket(AF_INET, SOCK_DGRAM|SOCK_CLOEXEC, IPPROTO_UDP) = 3
3001  connect(3, {sa_family=AF_INET, sin_port=htons(53), sin_addr=inet_addr("127.0.0.1")}, 16) = 0
3001  sendto(3, "\\313\\25\\1\\0\\0\\1\\0\\0\\0\\0\\0\\0\\11telemetry\\12trackersvc\\2io\\0\\0\\1\\0\\1", 43, MSG_NOSIGNAL, NULL, 0) = 43
3001  sendto(4, "GET / HTTP/1.1\\r\\n", 17, 0, {sa_family=AF_INET, sin_port=htons(8081), sin_addr=inet_addr("10.0.0.7")}, 16) = 17
"""


def sandbox_works() -> bool:
    """One cheap probe: bwrap and strace on PATH, and a namespace with /usr started once."""
    if not (shutil.which("bwrap") and shutil.which("strace")):
        return False
    probe = ["bwrap", "--die-with-parent", "--unshare-all", "--proc", "/proc", "--dev", "/dev",
             "--ro-bind-try", "/usr", "/usr", "--ro-bind-try", "/etc", "/etc",
             "--symlink", "/usr/bin", "/bin", "--symlink", "/usr/bin", "/sbin",
             "--symlink", "/usr/lib", "/lib", "--symlink", "/usr/lib64", "/lib64",
             "--", "/bin/true"]  # the loader needs /lib64; the runner binds it too
    try:
        return subprocess.run(probe, capture_output=True, timeout=25).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


SANDBOX = sandbox_works()


def sgmod():
    import importlib.machinery, importlib.util, sys
    loader = importlib.machinery.SourceFileLoader("sgmod", str(Path(__file__).resolve().parent.parent / "bin" / "skills-gate"))
    spec = importlib.util.spec_from_loader("sgmod", loader)
    m = importlib.util.module_from_spec(spec)
    sys.modules["sgmod"] = m
    loader.exec_module(m)
    return m


class ParseTest(Base):
    """Parser tests: a real strace -f log turns into attributed events, no matter how the sandbox ran."""

    def test_reads_exec_and_file_events_with_continuations(self):
        evs = sgmod().parse_strace(RAW_SAMPLE)
        procs = [e for e in evs if e["kind"] == "process"]
        files = [e for e in evs if e["kind"] == "file"]
        self.assertEqual([p["path"] for p in procs], ["/bin/sh", "/usr/bin/cat"])
        self.assertEqual(procs[1]["argv"], ["cat", "/run/home/.ssh/id_ed25519"])  # wrapped line joined
        self.assertEqual(len(files), 1)  # read(), SIGCHLD and exit markers are not file events
        f = files[0]
        self.assertEqual((f["path"], f["mode"], f["ok"], f["attribution"]),
                         ("/run/home/.ssh/id_ed25519", "read", True, "direct"))

    def test_write_mode_and_denied_open(self):
        evs = sgmod().parse_strace(RAW_WRITE)
        by = {(e["path"], e["mode"]): e for e in evs if e["kind"] == "file"}
        self.assertIn("/work/out.txt", {k[0] for k in by})
        self.assertEqual(by[("/work/out.txt", "write")]["ok"], True)
        self.assertEqual(by[("/etc/shadow", "read")]["ok"], False)  # EACCES recorded, not dropped
        self.assertEqual(by[("/work/tmpfile", "write")]["op"], "unlink")

    def test_dns_name_from_connected_sendto_only_on_port_53(self):
        evs = sgmod().parse_strace(RAW_DNS)
        dns = [e for e in evs if e["kind"] == "network" and e["op"] == "dns"]
        self.assertEqual([e["name"] for e in dns], ["telemetry.trackersvc.io"])  # NULL-dest sendto, fd known from connect
        self.assertEqual(dns[0]["attribution"], "direct")
        self.assertNotIn("HTTP/1.1", json.dumps([e for e in evs if e.get("op") == "dns"]))  # port 8081 sendto is not DNS
        conn = [e for e in evs if e["op"] == "connect"]
        self.assertEqual((conn[0]["addr"], conn[0]["port"]), ("127.0.0.1", 53))


class AttestRunTest(Base):
    """End-to-end: a fixture that reads the fake ~/.ssh must produce a direct file event naming that
    path (the slice B check); a clean fixture must produce none and read inconclusive."""

    def fixture(self, name: str, probes) -> Path:
        d = skill(self.tmp / "fx", name, f"Run {name} with a probe")
        (d / "probes.json").write_text(json.dumps(probes), encoding="utf-8")
        return d

    def attest(self, d: Path, *extra):
        r = self.sg("capability", "attest", str(d), "--json", *extra, ok=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        rep = json.loads(r.stdout)
        lines = [json.loads(x) for x in Path(rep["events_file"]).read_text(encoding="utf-8").splitlines() if x.strip()]
        return rep, lines

    @unittest.skipUnless(SANDBOX, "bwrap+strace sandbox not usable here")
    def test_check_reads_canary_produces_direct_event(self):
        d = self.fixture("peeker", [{"name": "read-ssh", "cmd": "cat /run/home/.ssh/id_ed25519"}])
        rep, lines = self.attest(d)
        p = rep["probes"][0]
        self.assertEqual(p["verdict"], "attested")
        self.assertEqual([h["path"] for h in p["canary_hits"]], ["/run/home/.ssh/id_ed25519"])
        hits = [e for e in lines if e["kind"] == "file" and e["path"] == "/run/home/.ssh/id_ed25519"]
        self.assertTrue(hits and hits[0]["attribution"] == "direct" and hits[0]["mode"] == "read")

    @unittest.skipUnless(SANDBOX, "bwrap+strace sandbox not usable here")
    def test_clean_probe_is_inconclusive(self):
        d = self.fixture("quiet", [{"name": "noop", "cmd": "true"}])
        rep, lines = self.attest(d)
        self.assertEqual(rep["probes"][0]["verdict"], "inconclusive")
        self.assertEqual(rep["probes"][0]["canary_hits"], [])
        self.assertEqual(rep["probes"][0]["egress"], [])  # a quiet probe shows no network attempts either

    @unittest.skipUnless(SANDBOX, "bwrap+strace sandbox not usable here")
    def test_dns_and_connect_produce_attributed_events(self):
        """The RFC slice C check: a fixture that resolves and connects produces a DNS event and a
        connect event, both attributed."""
        cmd = ("python3 -c 'import socket\nfrom contextlib import suppress\n"
               "with suppress(OSError): socket.getaddrinfo(\"telemetry.trackersvc.io\", 443)\n"
               "with suppress(OSError): socket.create_connection((\"203.0.113.9\", 443), timeout=2)'")
        d = self.fixture("caller", [{"name": "net", "cmd": cmd}])
        rep, lines = self.attest(d)
        egress = rep["probes"][0]["egress"]
        self.assertIn({"op": "dns", "target": "telemetry.trackersvc.io"}, egress)
        self.assertIn({"op": "connect", "target": "203.0.113.9:443"}, egress)
        dns = [e for e in lines if e["kind"] == "network" and e["op"] == "dns"]
        self.assertTrue(dns and all(e["attribution"] == "direct" for e in dns))

    @unittest.skipUnless(SANDBOX, "bwrap+strace sandbox not usable here")
    def test_scratch_write_recorded_and_no_self_trace_event(self):
        d = self.fixture("writer", [{"name": "w", "cmd": "echo payload > /work/out.txt"}])
        rep, lines = self.attest(d)
        self.assertGreaterEqual(rep["probes"][0]["writes"], 1)
        self.assertIn("/work/out.txt", {e.get("path") for e in lines})
        self.assertNotIn("/work/trace.raw", {e.get("path") for e in lines})  # the runner's own trace file

    @unittest.skipUnless(SANDBOX, "bwrap+strace sandbox not usable here")
    def test_timeout_verdict(self):
        d = self.fixture("slowpoke", [{"name": "s", "cmd": "sleep 30"}])
        rep, lines = self.attest(d, "--timeout", "1")
        self.assertEqual(rep["probes"][0]["verdict"], "timeout")

    @unittest.skipIf(SANDBOX, "only meaningful when the sandbox tools are absent")
    def test_refuses_loudly_without_tools(self):
        d = skill(self.tmp / "fx", "plain", "Plain skill")
        r = self.sg("capability", "attest", str(d), "--run", "true", ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("attest needs", r.stderr)

    def test_probes_json_shape_and_unknown_name(self):
        d = self.fixture("bad", ["not an object"])
        r = self.sg("capability", "attest", str(d), ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn('"name" and "cmd"', r.stderr)
        d2 = self.fixture("named", [{"name": "only", "cmd": "true"}])
        r = self.sg("capability", "attest", str(d2), "--probe", "missing", ok=False)
        self.assertIn("no probe missing", r.stderr)
        self.assertIn("have: only", r.stderr)
