# // spec: mon-enroll-01, mon-alert-01, mon-monitor-hub-01, rule-config-01, rule-fresh-01, fleet-add-01
"""DG-02 mon/session/rule qualification (DG02-U-044..046, U-068/069, U-001).

The sealed disposition gaps these controls answer, verbatim:

  mon-enroll-01  "module-level success is not an isolated row-specific
                  behavioral receipt" — the row's own nodes are run isolated
                  in this package's evidence; this module adds the identity
                  control the named tests read but never assert.
  mon-alert-01   same class — plus an independent control of the full dedupe
                  key (repo, check-class, runner) and affected-repo routing.
  mon-monitor-hub-01 "These do not establish the requirement that all
                  monitor-host duties are documented in
                  docs/runner-monitor-monitor-hub.md and that no host detail
                  or credential is committed." — the runbook contract is
                  controlled here for the first time.
  rule-config-01 "The schema scenario names schema-contract.json. The shipped
                  gate reads schema-health.json, so the specified filename did
                  not activate validation." — red-first: the SPECIFIED
                  filename now activates real validation.
  rule-fresh-01  "The specified disabled-by-default skip notice did not
                  appear. A successful scan of enabled families does not
                  satisfy the fresh-install scenario." — reproduced red as a
                  named xfail 2026-12-05; the lead adjudicated (Option A: the
                  scenario's promise is the contract) and landed the fix with
                  the wave-2 package: the SHIPPED DEFAULT
                  (templates/silent-success-rules.default.json) ships every
                  family enabled:false, DevGate's own opt-in lives in its
                  project overlay, and the control below is green.
  fleet-add-01   "fleet walkthrough unit test passes, but its contract test
                  does not independently verify every operational walkthrough
                  requirement" — an independent contract control of EVERY
                  operational walkthrough requirement.

Real calls throughout: the real hub HTTP server, the real
hub.alerts.GitHubIssueNotifier against a local fake issues API, the real
schema-health-check.mjs under node, the real silent-success-scan.sh under bash,
and the real shipped template/doc files. Child processes receive explicit repo
roots and paths.

    python3 -m pytest tests/test_mon_session_rule_qualification.py
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hub.alerts import GitHubIssueNotifier  # noqa: E402
from hub.config import Config  # noqa: E402
from hub.server import create_server  # noqa: E402

RUNBOOK = REPO / "docs" / "runner-monitor-monitor-hub.md"
WALKTHROUGH = REPO / "templates" / "runner" / "add-a-runner.md"
RUNNER_README = REPO / "templates" / "runner" / "README.md"
RUNNER_QUADLET = REPO / "templates" / "runner" / "self-hosted-runner.container"
SCHEMA_GATE = REPO / "scripts" / "schema-health-check.mjs"
SILENT_SCAN = REPO / "scripts" / "silent-success-scan.sh"


# ---------------------------------------------------------------------------
# mon-enroll-01 — the recorded runner identity (real hub HTTP)
# ---------------------------------------------------------------------------
class _Hub:
    """A live hub on an ephemeral loopback port (real create_server)."""

    def __init__(self, tmp_path: Path, enrollment_token: str):
        config = Config()
        config.data_dir = str(tmp_path / "hubdata")
        self.server = create_server(config, bind=("127.0.0.1", 0))
        self.port = self.server.server_address[1]
        self.state = self.server.hub_state  # type: ignore[attr-defined]
        self.state.registry.add_enrollment_token(enrollment_token)
        self.state.registry.save()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self):
        while True:
            try:
                self.server.handle_request()
            except (OSError, ValueError):
                return

    def close(self):
        self.server.socket.close()
        self.server.server_close()

    def post(self, path: str, payload: dict) -> tuple[int, dict]:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:  # noqa: PERF203
            return e.code, json.loads(e.read().decode())


def test_enrollment_records_the_full_runner_identity(tmp_path):
    """mon-enroll-01 scenario: "the recorded runner identity is its name,
    repo, labels, and host alias" — asserted over the real /enroll intake."""
    hub = _Hub(tmp_path, "test-enroll-token-PLACEHOLDER")
    try:
        code, body = hub.post("/enroll", {
            "runner_name": "spoke-a", "repo": "OWNER/REPO",
            "labels": ["devgate", "gpu"], "host_alias": "host-a",
            "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 200, body
        row = hub.state.registry.find_runner("spoke-a")
        assert row is not None
        assert row["name"] == "spoke-a"
        assert row["repo"] == "OWNER/REPO"
        assert row["labels"] == ["devgate", "gpu"]
        assert row["host_alias"] == "host-a"
    finally:
        hub.close()


# ---------------------------------------------------------------------------
# mon-alert-01 — the dedupe key is (repo, check-class, runner), outbound-only
# ---------------------------------------------------------------------------
class _FakeIssues(BaseHTTPRequestHandler):
    """The GitHub issues surface GitHubIssueNotifier writes to (outbound)."""

    open_issues: dict = {}
    events: list = []

    def log_message(self, fmt, *args):
        pass

    def _reply(self, code: int, payload: dict):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        repo = self.path.split("/repos/", 1)[1].split("/issues", 1)[0]
        if self.path.endswith("/comments"):
            _FakeIssues.events.append(("comment", repo, payload))
            self._reply(201, payload)
            return
        number = len(_FakeIssues.open_issues) + 1
        _FakeIssues.open_issues[(repo, payload["title"])] = number
        _FakeIssues.events.append(("issue", repo, payload))
        self._reply(201, dict(payload, number=number))

    def do_GET(self):
        # the search API the dedupe path uses: /search/issues?q=...
        from urllib.parse import parse_qs, unquote, urlparse
        query = unquote(parse_qs(urlparse(self.path).query).get("q", [""])[0])
        repo_m = re.search(r"repo:(\S+)", query)
        title_m = re.search(r'in:title "(.+?)"', query)
        items = [{"number": n, "title": t, "state": "open"}
                 for (r, t), n in _FakeIssues.open_issues.items()
                 if repo_m and r == repo_m.group(1)
                 and title_m and title_m.group(1) == t]
        self._reply(200, {"items": items})


def test_the_alert_dedupe_key_is_repo_check_class_runner_and_files_on_the_affected_repo(tmp_path):
    """mon-alert-01: one open issue per (repo, check-class, runner); a
    recurrence comments; the issue lands on the AFFECTED repo — every write is
    an outbound API call from the hub (no inbound path is exercised)."""
    _FakeIssues.open_issues = {}
    _FakeIssues.events = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeIssues)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    api = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        sink = GitHubIssueNotifier(api_base=api, token="tok-PLACEHOLDER",
                                   alerts_dir=str(tmp_path),
                                   comment_cooldown_sec=0.0)
        sink.raise_alert("OWNER/REPO", "coherence_failure", "spoke-a", "stall")
        sink.raise_alert("OWNER/REPO", "coherence_failure", "spoke-a", "stall again")
        sink.raise_alert("OWNER/REPO", "queue_stall", "spoke-a", "queue")
        sink.raise_alert("OWNER/OTHER", "coherence_failure", "spoke-a", "stall")
        sink.raise_alert("OWNER/REPO", "coherence_failure", "spoke-b", "stall")
        kinds = [e[0] for e in _FakeIssues.events]
        repos = [e[1] for e in _FakeIssues.events]
        # first -> issue; recurrence of the same key -> comment, never a second
        # issue; each other key component (class, repo, runner) opens its own.
        assert kinds == ["issue", "comment", "issue", "issue", "issue"], kinds
        assert repos == ["OWNER/REPO", "OWNER/REPO", "OWNER/REPO",
                         "OWNER/OTHER", "OWNER/REPO"], repos
        # the append-only JSONL log rides every alert (hub volume, daily file)
        log_file = next(tmp_path.glob("alerts-*.jsonl"))
        rows = [json.loads(line) for line in
                log_file.read_text().splitlines() if line.strip()]
        assert len(rows) == 5
        assert {(r["repo"], r["check_class"], r["runner"]) for r in rows} == {
            ("OWNER/REPO", "coherence_failure", "spoke-a"),
            ("OWNER/REPO", "queue_stall", "spoke-a"),
            ("OWNER/OTHER", "coherence_failure", "spoke-a"),
            ("OWNER/REPO", "coherence_failure", "spoke-b")}
    finally:
        server.shutdown()


# ---------------------------------------------------------------------------
# mon-monitor-hub-01 — the runbook contract, off-repo duties
# ---------------------------------------------------------------------------
def test_the_runbook_alone_documents_every_monitor_hub_machine_duty():
    """The six duties the scenario names, each documented ON the hub machine
    so a bare machine can be rebuilt from the runbook alone."""
    text = RUNBOOK.read_text(encoding="utf-8")
    duties = {
        "create the hub volume": "podman volume create devgate-hub-data",
        "mint the GitHub API token into a chmod-600 env drop-in":
            "chmod 600 ~/.config/containers/systemd/devgate-hub.secrets.env",
        "mint enrollment tokens into the chmod-600 env drop-in":
            "HUB_ENROLLMENT_TOKENS=",
        "bind the listen address to loopback or LAN only":
            "explicit bind, never `0.0.0.0`",
        "enable linger": 'loginctl enable-linger "$USER"',
        "start the quadlet": "systemctl --user start devgate-hub",
    }
    for duty, needle in duties.items():
        assert needle in text, f"runbook does not document: {duty}"
    assert "Nothing in this repository is a secret" in text
    # every quick-reference step is performed ON a machine the runbook itself
    # names — no step is deferred to reading this repository
    for row in re.findall(r"^\| \d+ \| (.+?) \| (.+?) \|", text, re.M):
        step, where = row
        assert "hub machine" in where or "spoke machine" in where or \
            "repo" in where, f"step has no machine: {step}"


def test_no_runbook_step_reads_a_secret_from_this_repository():
    """Scenario: "no step requires reading a secret from this repository" —
    secrets are MINTED on the hub machine and every chmod-600 target lives
    outside the repo tree; no command writes a secret into the repo."""
    text = RUNBOOK.read_text(encoding="utf-8")
    for target in re.findall(r"chmod 600 (\S+)", text):
        assert target.startswith(("~", "$HOME", "/run", "<")), \
            f"chmod-600 target inside the repo tree: {target}"
    assert "secrets.token_hex" in text, "enrollment tokens must be minted on the hub"
    assert re.search(r"cat > ~/\.config/containers/systemd/devgate-hub\.secrets\.env", text)
    # placeholders in the example, never literal credential values
    for value in re.findall(r"^[A-Z_]+=(\S+)$", text, re.M):
        assert value.startswith("<") or value.startswith("$"), \
            f"literal credential value in the runbook: {value}"
    assert not re.search(r">\s*(?:docs|\.guardrails|openspec)/", text), \
        "runbook must not write a secret into the repository tree"


def test_the_monitor_hub_surfaces_carry_no_committed_credential_token_or_host_detail():
    """The requirement's "SHALL NOT be represented by any committed
    credential, token, or host detail" over the runbook and every shipped
    runner-monitor surface. Placeholder/documentation space (TEST-NET,
    loopback, link-local, the unspecified bind) is not host data; the runbook's
    one named container-internal address is the hygiene control's pinned,
    documented constant (docs/runner-monitor-monitor-hub.md), never a fleet
    host — every other address is a finding."""
    allowed_constant = "10.0.2.100"  # slirp4netns container-internal; named
    files = [RUNBOOK] + sorted((REPO / "templates" / "runner-monitor").rglob("*"))
    doc_nets = ("127.", "0.0.0.0", "169.254.", "192.0.2.", "198.51.100.", "203.0.113.")
    findings = []
    for path in files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(REPO)
        findings += [f"{rel}: token-value {m.group(0)[:8]}"
                     for m in re.finditer(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}", text)]
        findings += [f"{rel}: credentialed-url {m.group(0)[:16]}"
                     for m in re.finditer(r"://[^/\s:@]+:[^/\s@]+@", text)]
        for m in re.finditer(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text):
            ip = m.group(0)
            if text[m.end():m.end() + 2].startswith("/") or \
                    ip.startswith(doc_nets) or ip == allowed_constant:
                continue  # CIDR network declaration, placeholder space, or
            # the runbook's one named container-internal constant
            findings.append(f"{rel}: host-ip {ip}")
        findings += [f"{rel}: private-hostname {m.group(0)}"
                     for m in re.finditer(r"\b[\w-]+\.(?:local|lan|internal|home)\b", text)]
    assert findings == [], f"committed host detail: {findings}"


# ---------------------------------------------------------------------------
# rule-config-01 — the specified filename activates validation (red-first)
# ---------------------------------------------------------------------------
def _make_db(path: Path, with_column: bool = True) -> None:
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE t (%s)" % ("c TEXT" if with_column else "other TEXT"))
    con.commit()
    con.close()


def _run_schema_gate(tmp_path: Path, files: dict[str, dict], db: Path):
    for name, cfg in files.items():
        target = tmp_path / ".guardrails" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(cfg), encoding="utf-8")
    return subprocess.run(
        ["node", str(SCHEMA_GATE), "--db", str(db)],
        capture_output=True, text=True, encoding="utf-8",
        env=dict(os.environ, DEVGATE_PROJECT_ROOT=str(tmp_path)), timeout=60)


GOOD_CFG = {"adapter": "sqlite", "expected_columns": [["t", "c", "TEXT"]]}


def test_the_specified_schema_contract_filename_activates_validation(tmp_path):
    """The gate-configuration-contract scenario: WHEN
    <project>/.guardrails/schema-contract.json declares an adapter and
    expected columns THEN schema-health-check validates against it — and a
    column missing from the real database is reported, so the file really
    activated validation (not a vacuous pass)."""
    db = tmp_path / "app.db"
    _make_db(db)
    r = _run_schema_gate(tmp_path, {"schema-contract.json": GOOD_CFG}, db)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "all checks passed" in r.stdout
    # and the same specified filename drives a REAL failure
    bad_db = tmp_path / "bad.db"
    _make_db(bad_db, with_column=False)
    r = _run_schema_gate(tmp_path, {"schema-contract.json": GOOD_CFG}, bad_db)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "Missing column: t.c" in r.stdout + r.stderr


def test_the_documented_schema_health_filename_still_validates(tmp_path):
    """AGENTS.md documents <project>/.guardrails/schema-health.json; that
    contract keeps working unchanged (no regression for documented users)."""
    db = tmp_path / "app.db"
    _make_db(db)
    r = _run_schema_gate(tmp_path, {"schema-health.json": GOOD_CFG}, db)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "all checks passed" in r.stdout


def test_two_disagreeing_schema_contract_files_fail_closed(tmp_path):
    """Both names present with DIFFERENT contracts is an ambiguity, not a
    silent pick: named fail-closed error, never a validation of one of them."""
    db = tmp_path / "app.db"
    _make_db(db)
    r = _run_schema_gate(tmp_path, {
        "schema-contract.json": GOOD_CFG,
        "schema-health.json": {"adapter": "sqlite",
                               "expected_columns": [["t", "zzz", "TEXT"]]}}, db)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "disagree" in (r.stdout + r.stderr)


# ---------------------------------------------------------------------------
# rule-fresh-01 — the fresh-install skip notice (lead-adjudicated Option A;
# the shipped default now ships every family enabled:false)
# ---------------------------------------------------------------------------
def _stage_silent_scan(dest: Path) -> None:
    (dest / "scripts" / "lib").mkdir(parents=True, exist_ok=True)
    for rel in ("silent-success-scan.sh", "gate_overlay.py", "gate_common.py",
                "legacy_status.py", "legacy_seal_io.py",
                "legacy_provenance.py", "lib/project_root.py",
                "lib/scope_walk.py"):
        target = dest / "scripts" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((REPO / "scripts" / rel).read_text(encoding="utf-8"),
                          encoding="utf-8")


def test_a_fresh_consumer_with_no_overlay_gets_the_skip_notice(tmp_path):
    """rule-fresh-01 scenario: silent-success-scan on a fresh consumer with
    no overlay prints the no-families-enabled skip notice and exits 0."""
    dg = tmp_path / ".devgate"
    (dg / ".guardrails" / "prevention-rules").mkdir(parents=True)
    (dg / ".guardrails" / "silent-success-allowlist.json").write_text(
        json.dumps({"entries": []}), encoding="utf-8")
    (dg / ".guardrails" / "scope.json").write_text(
        (REPO / ".guardrails" / "scope.json").read_text(encoding="utf-8"),
        encoding="utf-8")
    # what a consumer's pin actually carries: the SHIPPED DEFAULT (every
    # family enabled:false — rule-fresh-01) at the pin's templates/ path,
    # plus this repo's own opt-in overlay under .devgate/ — which is inert
    # for the consumer (the project overlay lives at the PROJECT root).
    (dg / "templates").mkdir()
    (dg / "templates" / "silent-success-rules.default.json").write_text(
        (REPO / "templates" /
         "silent-success-rules.default.json").read_text(encoding="utf-8"),
        encoding="utf-8")
    (dg / ".guardrails" / "prevention-rules" / "silent-success-rules.json").write_text(
        (REPO / ".guardrails" / "prevention-rules" /
         "silent-success-rules.json").read_text(encoding="utf-8"), encoding="utf-8")
    _stage_silent_scan(dg)
    r = subprocess.run(
        ["bash", str(dg / "scripts" / "silent-success-scan.sh")],
        cwd=str(tmp_path), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "no families enabled" in r.stdout, (
        "fresh install must print the no-families-enabled skip notice; got: "
        + r.stdout)


# ---------------------------------------------------------------------------
# fleet-add-01 — the independent walkthrough contract
# ---------------------------------------------------------------------------
def test_the_walkthrough_covers_every_operational_add_runner_requirement():
    text = WALKTHROUGH.read_text(encoding="utf-8")
    # shared entrypoint bind-mount, never a fork; dedicated work volume
    assert "Do NOT fork the entrypoint" in text
    assert re.search(r"bind-mount the \*\*shared\*\* entrypoint", text)
    assert "devgate-runner-<project>-work:/_work" in text
    # token drop-in: the documented command writes EXACTLY the file the
    # shipped quadlet reads (one canonical secrets mechanism)
    quadlet = RUNNER_QUADLET.read_text(encoding="utf-8")
    env_target = re.search(r"EnvironmentFile=(-?)%h(\S+)", quadlet)
    assert env_target, "shipped quadlet must declare EnvironmentFile="
    assert f"~{env_target.group(2)}" in text, (
        "walkthrough's token drop-in must be the file the quadlet reads")
    assert "chmod 600" in text
    # registration + verification steps
    for needle in ("systemctl --user daemon-reload",
                   "systemctl --user start devgate-runner-<project>",
                   "actions/runners", "podman logs", "Listening for Jobs"):
        assert needle in text, f"walkthrough misses verification step: {needle}"
    # durability requirement
    assert "## 5. Durability" in text
    assert ".credentials_rsaparams" in text


def test_the_walkthrough_documents_both_submodule_transport_options():
    text = WALKTHROUGH.read_text(encoding="utf-8")
    assert re.search(r"Public submodule.*?HTTPS", text, re.S)
    assert re.search(r"Zero credential needed", text)
    assert re.search(r"Private submodule.*?SSH with a per-repo deploy key", text, re.S)
    assert "per-repo" in text


def test_the_walkthrough_is_secret_free_with_role_placeholders_only():
    text = WALKTHROUGH.read_text(encoding="utf-8")
    findings = []
    findings += [f"token-value {m.group(0)[:8]}" for m in re.finditer(
        r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}", text)]
    findings += [f"credentialed-url {m.group(0)[:16]}" for m in re.finditer(
        r"://[^/\s:@]+:[^/\s@]+@", text)]
    findings += [f"host-ip {m.group(0)}" for m in re.finditer(
        r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text)
        if not text[m.end():m.end() + 2].startswith("/")
        and not m.group(0).startswith(("127.", "0.0.0.0", "169.254.",
                                       "192.0.2.", "198.51.100.", "203.0.113."))]
    findings += [f"private-hostname {m.group(0)}" for m in re.finditer(
        r"\b[\w-]+\.(?:local|lan|internal|home)\b", text)]
    # every github.com reference is the OWNER/REPO role placeholder
    for m in re.finditer(r"github\.com/([\w.-]+/[\w.-]+)", text):
        assert m.group(1).startswith("OWNER/REPO"), f"real repo named: {m.group(1)}"
    assert findings == [], f"walkthrough carries host detail: {findings}"


def test_the_walkthrough_honors_base_own_01_and_points_to_private_infra():
    text = WALKTHROUGH.read_text(encoding="utf-8")
    # base-own-01: never instruct editing inside a .devgate/ submodule
    for line in text.splitlines():
        if ".devgate" in line:
            assert not re.search(r"(?:edit|write|sed -i|>\s*)\S*\.devgate", line), \
                f"instructs editing inside .devgate/: {line}"
    assert re.search(r"private (?:infra|fleet) (?:repo|doc)", text), \
        "walkthrough must point to the operator's private infra repo"
    # discoverability, independently of the existing unit test
    assert "add-a-runner.md" in RUNNER_README.read_text(encoding="utf-8")
