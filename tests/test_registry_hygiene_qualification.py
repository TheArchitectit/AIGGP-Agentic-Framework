# // spec: mon-registry-01
"""DG02-U-075 qualification — registry placement and committed host-data
hygiene (mon-registry-01).

The sealed gap: "Persistent volume deployment and complete committed host-data
hygiene need row-bound evidence."

Controls:

  * the registry is instance state on the hub's persistent volume: the real
    deployment quadlet mounts a named volume at the hub data dir, the real
    Config resolves runners.json under that dir, and a REAL enrollment over
    the real HTTP intake writes it there and nowhere in the repository;
  * the committed tree carries no host data — tokens, non-placeholder host
    IPs, credentialed URLs — over the shipped runner-monitor surface, with
    planted-violation NEGATIVE CONTROLS proving the scan detects each class,
  * the complete committed tree scan is pinned to exactly the named historical
    findings (routed to the lead) so any NEW committed host IP fails.

The registry example is held to its own declaration ("placeholder values
only") — a real machine alias in it is host data.
"""
import http.client
import ipaddress
import json
import re
import socket
import sys
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hub.coherence import schemacheck  # noqa: E402
from hub.config import Config  # noqa: E402
from hub.server import create_server  # noqa: E402

QUADLET = REPO / "templates" / "runner-monitor" / "devgate-hub.container"
EXAMPLE = REPO / "hub" / "schema" / "runners.example.json"
SCHEMA = REPO / "hub" / "schema" / "runners.schema.json"

_TOKEN = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|ghu_[A-Za-z0-9]{20,}"
    r"|ghs_[A-Za-z0-9]{20,}|ghr_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}"
    r"|BEGIN [A-Z ]*PRIVATE KEY)")
_CRED_URL = re.compile(r"https?://[^\s/\"'`>]+:[^\s/\"'`>@]+@")
# The credential slot of a printf format string carries the value at RUNTIME
# ("%s" is the placeholder, the token rides argv) — a template, never
# committed host data (the credentialed-clone lane's git-credentials write).
_FORMAT_PLACEHOLDER = re.compile(r"%[0-9.]*[svd@%]|\{\}")


def _host_data_findings(text: str) -> list:
    """The three classes mon-registry-01 names: tokens, host IPs, and
    credentialed hostnames (URLs with credentials)."""
    found = [f"token:{m.group(1)[:12]}" for m in _TOKEN.finditer(text)]
    found += [f"host-ip:{ip}" for ip in _host_ips(text)]
    for m in _CRED_URL.finditer(text):
        whole = m.group(0)
        authority = whole.split("//", 1)[1].rstrip("@")
        if ":" in authority:
            secret = authority.split(":", 1)[1]
            if _FORMAT_PLACEHOLDER.fullmatch(secret):
                continue  # a format string: the value is not in the bytes
        found.append(f"credentialed-url:{whole[:24]}")
    return found
_V4 = re.compile(
    r"(?<![0-9A-Za-z.])([0-9]{1,3}(?:\.[0-9]{1,3}){3})(?![0-9A-Za-z.\-])")

# Placeholder / infrastructure address space: loopback, the wildcard
# placeholders, IANA documentation ranges (TEST-NET-1/2/3), the reserved
# "this network" 0.0.0.0/8, and link-local (which carries the well-known cloud
# metadata constant 169.254.169.254 — code detects it on purpose). An address
# OUTSIDE these is host data unless proven otherwise.
_PLACEHOLDER_NETS = tuple(ipaddress.ip_network(n) for n in (
    "127.0.0.0/8", "0.0.0.0/32", "0.0.0.0/8", "192.0.2.0/24",
    "198.51.100.0/24", "203.0.113.0/24", "169.254.0.0/16"))


def _host_ips(text: str) -> list:
    """Non-placeholder IPv4 literals that are host addresses (not CIDR nets)."""
    out = []
    for m in _V4.finditer(text):
        try:
            addr = ipaddress.ip_address(m.group(1))
        except ValueError:
            continue
        if any(addr in net for net in _PLACEHOLDER_NETS):
            continue
        nxt = text[m.end():m.end() + 3]
        if nxt.startswith("/") and nxt[1:2].isdigit():
            continue  # a network declaration (CIDR), not a host address
        out.append(str(addr))
    return out


def _tracked(paths: tuple) -> list:
    import subprocess
    files = subprocess.run(["git", "ls-files", "--", *paths],
                           cwd=str(REPO), capture_output=True, text=True,
                           check=True).stdout.splitlines()
    return [REPO / f for f in files]


# --- persistent volume deployment -------------------------------------------


def test_the_registry_lives_on_the_hub_s_persistent_volume(tmp_path):
    """Deployment + write path, end to end: the quadlet mounts a named
    persistent volume at the data dir; a REAL enrollment over the real HTTP
    intake writes runners.json under that dir and NO registry state lands in
    the repository."""
    text = QUADLET.read_text()
    assert re.search(r"^Volume=devgate-hub-data:/data$", text, re.M), \
        "the hub quadlet must mount a named persistent volume at the data dir"
    assert re.search(r"^Environment=HUB_DATA_DIR=/data$", text, re.M)

    config = Config()
    config.data_dir = str(tmp_path / "hubdata")
    assert config.registry_path == str(tmp_path / "hubdata" / "runners.json")
    config.bind_host = "127.0.0.1"
    server = create_server(config, bind=("127.0.0.1", 0))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        state = server.hub_state  # type: ignore[attr-defined]
        state.registry.add_enrollment_token("tok-registry-hygiene")
        state.registry.save()
        conn = http.client.HTTPConnection(
            "127.0.0.1", server.server_address[1], timeout=5)
        conn.request("POST", "/enroll", body=json.dumps({
            "enrollment_token": "tok-registry-hygiene",
            "runner_name": "r-hygiene", "repo": "OWNER/REPO",
            "labels": ["devgate"], "host_alias": "h1"}).encode(),
            headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        assert resp.status == 200, resp.read()
        resp.read()
        conn.close()
    finally:
        server.shutdown()
        server.server_close()

    registry_path = Path(config.registry_path)
    assert registry_path.is_file(), "the registry must exist on the data dir"
    doc = json.loads(registry_path.read_text(encoding="utf-8"))
    errs = schemacheck.validate(doc, json.loads(SCHEMA.read_text()))
    assert errs == [], f"the live registry violates its own schema: {errs}"
    assert any(r.get("name") == "r-hygiene" for r in doc["runners"]), doc
    # Instance state is on the volume — nothing in the repository tree.
    assert not (REPO / "runners.json").exists()
    assert str(registry_path).startswith(str(tmp_path)), registry_path


def test_the_registry_example_is_placeholder_valued_only():
    """The committed example declares 'placeholder values only' — a real
    machine alias or live address in it is host data. Red-first: the shipped
    example carried the live fleet alias 'ci-host-a' and a CGNAT address."""
    doc = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    offenders = []
    for runner in doc["runners"]:
        for key in ("name", "host_alias"):
            if not str(runner.get(key, "")).startswith("example"):
                offenders.append((key, runner.get(key)))
        if runner.get("address") and _host_ips(f"x {runner['address']}"):
            offenders.append(("address", runner["address"]))
        if not re.match(r"^sha256:0+[0-9a-f]*$",
                        runner.get("heartbeat_token_hash") or ""):
            offenders.append(("heartbeat_token_hash",
                              runner.get("heartbeat_token_hash")))
    if "PLACEHOLDER" not in (doc.get("token_salt") or ""):
        offenders.append(("token_salt", doc.get("token_salt")))
    for tok in doc.get("enrollment_tokens", []):
        if "PLACEHOLDER" not in tok:
            offenders.append(("enrollment_tokens", tok))
    assert not offenders, f"the example carries non-placeholder values: {offenders}"
    assert _host_data_findings(EXAMPLE.read_text()) == []


# --- committed host-data hygiene -------------------------------------------


def test_shipped_runner_monitor_files_carry_no_host_data():
    """The row's scenario, over the complete shipped runner-monitor surface:
    no tokens, no non-placeholder host IPs, no credentialed URLs."""
    surface = _tracked(("hub", "templates", "scripts", "container"))
    findings = {}
    for path in surface:
        text = path.read_text(encoding="utf-8", errors="replace")
        hits = _host_data_findings(text)
        if hits:
            findings[str(path.relative_to(REPO))] = hits
    assert not findings, f"committed host data in shipped files: {findings}"


def test_the_host_data_scan_catches_each_class_it_claims(tmp_path):
    """Negative controls: each planted class is detected (the scan cannot pass
    vacuously), and placeholder-only content is not flagged."""
    planted = tmp_path / "planted.txt"
    planted.write_text(
        "token ghp_Zz9CanaryValueNeverARealToken00\n"
        "host 100.64.0.101\n"  # guardrails-allow FAIL-e35dc2c7: planted negative control — the scan must catch this value
        "url https://user:pass@fleet-host.internal/\n", encoding="utf-8")
    hits = _host_data_findings(planted.read_text())
    assert any(h.startswith("token:") for h in hits), hits
    assert "host-ip:100.64.0.101" in hits, hits  # guardrails-allow FAIL-e35dc2c7: the negative control asserts the planted value is detected
    assert any(h.startswith("credentialed-url:") for h in hits), hits

    clean = tmp_path / "clean.txt"
    clean.write_text(
        "bind 127.0.0.1 or 0.0.0.0; example 203.0.113.10 and 192.0.2.7\n"
        "range 192.168.0.0/16; metadata constant 169.254.169.254\n",
        encoding="utf-8")
    assert _host_data_findings(clean.read_text()) == []


# Named, routed findings in the complete committed tree, outside the excluded
# classes below. Each entry is name-and-address exact: any NEW committed host
# IP in shipped or documented content fails this control. The archived design
# doc's two addresses are LIVE FLEET DATA (routed to the lead — historical
# content is not rewritten here). Link-local (the cloud metadata constant
# 169.254.169.254) and the placeholder/documentation space are classified
# non-host-data by the scan itself.
_NAMED_TREE_FINDINGS = {
    "openspec/changes/archive/2026-10-01-devgate-spec-coherence-service/design.md":
        ["100.64.0.103", "100.64.0.102"],   # ROUTED: live fleet addresses
    # Not fleet host data: the slirp4netns container-internal address, named
    # in the runbook as the hub's enforced bind target (mon-local-01). It is
    # documentation of the container's own interface, never a fleet host.
    "docs/runner-monitor-monitor-hub.md":
        ["10.0.2.100"],
}

# Classes excluded from the complete-tree EQUALITY, each by design:
#   * tests/ — test fixtures deliberately plant host-shaped values (classifier
#     inputs, redaction fixtures, negative controls); the shipped-surface
#     control above covers every shipped file exhaustively;
#   * the audit trail — the failure registry and every qualification
#     package's evidence NAME the findings they report (disposition records
#     quote the classified values), so they must quote the values.
# The scan still walks every other tracked file (the runner-monitor scenario:
# "the repo is scanned for secrets/host detail").
# The boundary's own test fixtures are excluded via the gate's name for the
# boundary, imported from the one exempt file allowed to name it — the
# boundary contract forbids open-core code from carrying the name itself, and
# the exempt list is pinned so it cannot grow quietly.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_boundary import BOUNDARY_DIRNAME  # noqa: E402

_TREE_SCAN_EXCLUDES = ("tests/", f"{BOUNDARY_DIRNAME}/tests/",
                       "openspec/changes/qualify-dg02-",
                       ".guardrails/failure-registry.jsonl")


def _audit_trail_archived(rel: str) -> bool:
    """The audit-trail exclusion survives the archive move: a qualify-dg02
    qualification package is audit trail whether active or archived (its
    evidence NAMES the findings it reports — disposition records quote the
    classified values). The exclusion prefix missed the archive move (the
    same lesson as the manifest/evidence/allowlist path pins); the archived
    package segment carries its date, so the match is on the segment."""
    parts = rel.split("/")
    return (len(parts) > 3 and parts[0] == "openspec"
            and parts[1] == "changes" and parts[2] == "archive"
            and "qualify-dg02-" in parts[3])


def test_the_complete_committed_tree_carries_only_the_named_historical_host_data():
    """Complete committed host-data hygiene: scan EVERY tracked file outside
    the excluded classes for host IPs and require the finding set to be
    exactly the named set above."""
    found = {}
    for path in _tracked((".",)):
        rel = str(path.relative_to(REPO))
        if (rel.startswith(_TREE_SCAN_EXCLUDES) or rel in _TREE_SCAN_EXCLUDES
                or _audit_trail_archived(rel)):
            continue
        if path.suffix in (".png", ".jpg", ".pdf", ".zip", ".gz", ".whl"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        ips = sorted(set(_host_ips(text)))
        if ips:
            found[rel] = ips
    assert found == _NAMED_TREE_FINDINGS, (
        f"committed host IPs outside the named findings: "
        f"{ {k: v for k, v in found.items() if _NAMED_TREE_FINDINGS.get(k) != v} }")
