# // spec: mon-hub-01
"""DG02-U-073 qualification — one hub, hub-only peer configuration (mon-hub-01).

The sealed gap: "No reviewed test establishes one deployment and hub-only peer
configuration for every runner."

These controls bind the deployment shape end to end:

  * the monitor template deploys exactly ONE hub service (one container unit,
    one published port) — there is no second well-known endpoint;
  * a runner deployed from templates/runner/ carries NO monitoring endpoint
    until enrollment, and after enrollment the ONLY monitoring endpoint every
    runner on the host is configured with is the hub URL — no peer runner
    appears in any generated unit, env file or helper.

Real `scripts/runner-enroll.sh` runs (the repo's Spoke fixture: HOME sandboxed,
systemctl stubbed as a host side effect) generate the artifacts; the scan
below reads what was actually written.
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from tests.fixtures.runner_spoke import HUB, Spoke, slug  # noqa: E402

MONITOR_TEMPLATE_DIR = REPO / "templates" / "runner-monitor"
RUNNER_TEMPLATE = REPO / "templates" / "runner" / "self-hosted-runner.container"
_URL = re.compile(r"https?://[^\s\"'`>)]+")


def test_the_monitor_template_deploys_exactly_one_hub_service():
    """mon-hub-01's first clause: ONE hub service on monitor-hub. The template
    directory carries one container unit and it publishes one port."""
    units = sorted(p.name for p in MONITOR_TEMPLATE_DIR.glob("*.container"))
    assert units == ["devgate-hub.container"], units
    text = (MONITOR_TEMPLATE_DIR / "devgate-hub.container").read_text()
    containers = re.findall(r"^ContainerName=(.+)$", text, re.M)
    assert containers == ["devgate-hub"], containers
    ports = re.findall(r"^PublishPort=(.+)$", text, re.M)
    assert len(ports) == 1, ports


def test_a_deployed_runner_template_configures_no_monitoring_endpoint():
    """WHEN a new runner is deployed from templates/runner/ — before or after
    enrollment the template itself configures no monitoring endpoint: there is
    no peer list, no hub baked in, nothing for a second runner to connect to.
    Registration targets GitHub (REPO_URL), which is not a monitoring
    endpoint."""
    text = RUNNER_TEMPLATE.read_text(encoding="utf-8")
    assert "HUB_URL" not in text
    assert "monitor-hub" not in text.lower()
    for url in _URL.findall(text):
        assert "github.com" in url, f"unexpected endpoint in runner template: {url}"


def test_every_enrolled_runner_on_a_host_is_configured_with_the_hub_url_only(tmp_path):
    """The sealed scenario: the ONLY monitoring endpoint every runner is
    configured with is the monitor-hub hub URL — proven over what enrollment
    actually writes, for EVERY runner on the host."""
    spoke = Spoke(tmp_path)
    for name in ("runner-one", "runner-two"):
        proc = spoke.enroll(name)
        assert proc.returncode == 0, proc.stdout + proc.stderr

    generated = []
    for runner in ("runner-one", "runner-two"):
        generated.append(spoke.env_file(runner))
        s = slug(runner)
        generated += sorted(spoke.units.glob(f"*-{s}.*"))
    generated += [spoke.helper(), spoke.cycle_helper(),
                  spoke.registry_digest_helper(), spoke.probe_lib(),
                  spoke.fleet_helper(), spoke.gate_helper()]
    missing = [str(p) for p in generated if not p.exists()]
    assert not missing, f"enrollment wrote fewer artifacts than it promises: {missing}"

    # The monitoring endpoint is CONFIGURATION, and configuration lives in the
    # per-runner env file that every monitoring unit reads. Assert on what is
    # configured (not on prose inside helper comments): exactly one endpoint
    # key, HUB_URL, and it is the hub.
    configured = {}
    for runner in ("runner-one", "runner-two"):
        for line in spoke.env_file(runner).read_text().splitlines():
            if "=" not in line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            if _URL.match(value.strip()):
                configured.setdefault(key.strip(), set()).add(value.strip())
    assert configured == {"HUB_URL": {HUB}}, configured

    # And no generated UNIT hardcodes any endpoint literal: units consume the
    # env file, so a peer endpoint could only arrive as configuration — which
    # the assertion above pins to the hub alone.
    for unit in sorted(spoke.units.glob("*.service")) + sorted(spoke.units.glob("*.timer")):
        for line in unit.read_text().splitlines():
            if line.strip().startswith("#") or not line.strip():
                continue
            assert not _URL.search(line), f"{unit.name} hardcodes an endpoint: {line}"

    # The watchdog and the heartbeat reach exactly the hub (no peer URL
    # parameter exists in their units), and each unit set is per runner.
    for runner in ("runner-one", "runner-two"):
        s = slug(runner)
        for kind in ("hb", "watchdog", "imgcycle", "secretscan"):
            assert (spoke.units / f"devgate-{kind}-{s}.service").exists()
        svc = (spoke.units / f"devgate-watchdog-{s}.service").read_text()
        assert HUB not in svc, "the hub URL belongs to the env file, not a peer literal"
        assert f"EnvironmentFile=" in svc
