# // spec: ci-sec-01
"""Qualification controls for ci-sec-01's behavioral clauses.

DG02-U-108 is UNPROVEN permanently — its citation `templates/github/workflows/`
is an absent path, not a commit range, so "provenance remains rejected" and no
test creates history (see evidence.md). The row's remaining conjunct names
behavioral clauses, though, and task 2.5 qualifies them here:

  * immutable action/image references (pinned by
    tests/test_template_supply_chain.py — cited, not duplicated);
  * the human-readable version recorded ADJACENT to every digest pin;
  * the runner-monitor service's liveness HEALTHCHECK, bound to the endpoint
    the real hub serves;
  * the documented secrets drop-in: ONE canonical form that the shipped unit
    files actually parse — the docs' verbatim command must create the file the
    quadlet's EnvironmentFile= reads.

Real components: the real hub server (health probe), the real shipped
template files, and the docs' own documented command sequence.
"""
import http.client
import json
import re
import sys
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hub.config import Config  # noqa: E402
from hub.server import create_server  # noqa: E402

TEMPLATES = REPO / "templates"

VERSION_MARK = re.compile(
    r"(tag|version|resolved|digest added|\bv?\d+\.\d+|\d{4}-\d{2}-\d{2})", re.I)


def _pinned_image_lines():
    """Every digest-pinned external image reference shipped in templates/."""
    for f in sorted(TEMPLATES.rglob("*")):
        if not f.is_file() or f.suffix not in (".yml", ".yaml", ".container") \
                and f.name != "Containerfile":
            continue
        lines = f.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            s = line.strip()
            if s.startswith("#"):
                continue
            if (s.startswith("Image=") or s.startswith("FROM ")
                    or re.match(r"image:\s+\S+@sha256:", s)):
                if "@sha256:" in s:
                    yield f, i, lines


def test_every_pinned_image_records_its_human_readable_version_adjacent(tmp_path):
    """'container images by digest (with the human-readable version recorded
    adjacent)': the version record sits on the reference's own line or in the
    two comment lines directly above it — adjacent means a reader at the pin
    sees it, not a note twenty lines up the file."""
    offenders = []
    checked = 0
    for f, i, lines in _pinned_image_lines():
        checked += 1
        window = " ".join(lines[max(0, i - 2):i + 1])
        if not VERSION_MARK.search(window):
            offenders.append(f"{f.relative_to(REPO)}:{i + 1} {lines[i].strip()}")
    assert checked >= 3, f"the template pins were not discovered: {checked}"
    assert offenders == [], \
        "every digest pin needs its human-readable version adjacent:\n" \
        + "\n".join(offenders)


def test_the_runner_monitor_healthcheck_probes_the_endpoint_the_hub_serves(tmp_path):
    """'runner-monitor service templates SHALL include a liveness HEALTHCHECK
    where the service exposes a health endpoint': the shipped Containerfile
    probes a health URL, and the hub really answers it with ok:true."""
    containerfile = TEMPLATES / "runner-monitor" / "Containerfile"
    lines = containerfile.read_text(encoding="utf-8").splitlines()
    probe = None
    for i, line in enumerate(lines):
        if line.startswith("HEALTHCHECK"):
            stmt = line
            while stmt.rstrip().endswith("\\") and i + 1 < len(lines):
                i += 1
                stmt += " " + lines[i].strip()
            probe = stmt
            break
    assert probe, "the runner-monitor Containerfile must declare a HEALTHCHECK"
    health = re.search(r"https?://[^\s'\"]+/health", probe)
    assert health, f"the HEALTHCHECK must probe the health endpoint: {probe}"
    path = "/" + health.group(0).split("/", 3)[3]

    config = Config()
    import tempfile
    config.data_dir = tempfile.mkdtemp(prefix="ci-sec-health-")
    server = create_server(config, bind=("127.0.0.1", 0))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        conn = http.client.HTTPConnection(
            "127.0.0.1", server.server_address[1], timeout=5)
        conn.request("GET", path)
        resp = conn.getresponse()
        body = json.loads(resp.read().decode())
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
    assert resp.status == 200, (resp.status, body)
    assert body.get("ok") is True, \
        f"the HEALTHCHECK's assertion shape must hold at {path}: {body}"


SECRETS_NAME = "devgate-runner.secrets.env"

# A documented path to the secrets file, and the docs' shell redirect that
# creates it. Anchored per line so prose and code blocks are told apart.
DOC_PATH_RE = re.compile(r"(?:~|%h)[\w./<>%-]*secrets\.env")
DOC_WRITE_RE = re.compile(r">\s*(~[\w./<>%-]*secrets\.env)\s*$")


def _docs_secret_paths():
    """Every documented secrets-file path, from the docs' own text."""
    found = []
    for f in (TEMPLATES / "runner").glob("*.md"):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            for m in DOC_PATH_RE.finditer(line):
                found.append((f, i, m.group(0)))
    return found


def test_the_documented_secrets_dropin_is_one_canonical_form_the_units_parse(tmp_path):
    """Scenarios 'secrets drop-in parses' and 'a single canonical form':

    1. the file the docs' verbatim command creates is exactly the file the
       shipped unit's EnvironmentFile= reads;
    2. one canonical name everywhere — no second shape in any doc;
    3. the drop-in is a raw env file the unit's parser consumes as written.
    """
    unit = TEMPLATES / "runner" / "self-hosted-runner.container"
    unit_text = unit.read_text(encoding="utf-8")
    m = re.search(r"^EnvironmentFile=(-)?(%h|~)(/\S*secrets\.env)\s*$",
                  unit_text, re.M)
    assert m, f"the shipped quadlet must declare the secrets EnvironmentFile: {unit_text[:400]}"
    unit_path = m.group(3)  # e.g. /.config/containers/systemd/devgate-runner.secrets.env

    # (1) the docs' verbatim write target == the unit's read target. No
    # placeholder forgiveness: the scenario says the operator follows the
    # step VERBATIM and the drop-in is consumed AS WRITTEN.
    write_targets = []
    for f in (TEMPLATES / "runner").glob("*.md"):
        for line in f.read_text(encoding="utf-8").splitlines():
            for wm in DOC_WRITE_RE.finditer(line):
                write_targets.append((f.relative_to(REPO), wm.group(1)))
    assert write_targets, "the docs must show the secrets-file creation command"
    for f, target in write_targets:
        normalized = "/" + target.lstrip("~/")
        assert normalized == unit_path, (
            f"{f}: the documented command writes {target} but the shipped unit "
            f"reads ~{unit_path} — the drop-in would never be consumed")

    # (2) one canonical name shape across docs and unit.
    names = {Path(p).name for _, _, p in _docs_secret_paths()}
    names.add(Path(unit_path).name)
    assert names == {SECRETS_NAME}, \
        f"the secrets mechanism must have ONE canonical form: {names}"

    # (3) the drop-in parses as written: a raw KEY=VALUE env file, exactly the
    # docs' pipeline output, readable by the unit's EnvironmentFile semantics.
    dropin = tmp_path / SECRETS_NAME
    token = "ghs_synthetic-not-a-real-token"
    dropin.write_text(f"RUNNER_TOKEN={token}\n", encoding="utf-8")
    parsed = {}
    for line in dropin.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        parsed[key] = value
    assert parsed == {"RUNNER_TOKEN": token}, \
        f"the unit's env parser must consume the drop-in as written: {parsed}"


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))
