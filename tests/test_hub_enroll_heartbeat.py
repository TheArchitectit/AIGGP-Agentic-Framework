# spec: mon-enroll-01
"""Tests for hub/server.py (Sprint 2.3): enroll -> heartbeat -> stale cycle.

Spawns a fixture hub on an EPHEMERAL port (bind 0, read back) so tests never
collide with each other or with a real hub. Locks mon-enroll-01 (one-time
enrollment token, per-runner heartbeat token, revoke) and the /health
dead-man-switch endpoint shape.

Dual-runnable: pytest collects test_*; `python3 tests/test_hub_enroll_heartbeat.py` runs them too.
"""
import json
import sys
import threading
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.config import Config  # noqa: E402
from hub.server import create_server  # noqa: E402


class HubFixture:
    """A live hub subprocess-free fixture on an ephemeral port."""

    def __init__(self, tmp_path: Path, enrollment_token: str = "test-enroll-token-PLACEHOLDER"):
        config = Config()
        config.data_dir = str(tmp_path / "hubdata")
        self.config = config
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
                # close() unblocks this thread by closing the listening socket,
                # and the exception that surfaces from a closed descriptor is
                # platform-shaped: POSIX raises OSError, Windows raises
                # ValueError("Invalid file descriptor: -1") from the selector's
                # fileno(). Both mean "shut down", not "the server broke" —
                # catching only OSError left the shutdown racing the
                # interpreter's teardown as an unhandled thread exception,
                # which pytest reports as a warning attached to an unrelated
                # test.
                return

    def close(self):
        import socket
        # close the listening socket to unblock handle_request
        self.server.socket.close()
        self.server.server_close()

    def post(self, path: str, payload: dict) -> tuple[int, dict]:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:  # noqa: PERF203
            return e.code, json.loads(e.read().decode())

    def get(self, path: str) -> tuple[int, dict]:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:  # noqa: PERF203
            return e.code, json.loads(e.read().decode())


def test_enroll_happy_path(tmp_path):
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.post("/enroll", {
            "runner_name": "r1", "repo": "OWNER/REPO", "labels": ["devgate"],
            "host_alias": "monitor-hub", "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 200, body
        assert body["ok"] is True
        assert body["heartbeat_token"]
        # one-time token is consumed: replay fails with 401
        code2, body2 = hub.post("/enroll", {
            "runner_name": "r2", "repo": "OWNER/REPO",
            "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code2 == 401, body2
        assert body2["error"] == "unknown_or_revoked_token"
    finally:
        hub.close()


def test_enroll_bad_request_and_conflict(tmp_path):
    hub = HubFixture(tmp_path)
    try:
        # missing repo -> 400
        code, body = hub.post("/enroll", {"runner_name": "r1",
                                          "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 400 and body["error"] == "bad_request"
        # enroll r1, then re-enroll same name -> 409
        code, _ = hub.post("/enroll", {"runner_name": "r1", "repo": "OWNER/REPO",
                                       "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 200
        # need a second token for the conflict probe
        hub.state.registry.add_enrollment_token("second-token-PLACEHOLDER")
        code, body = hub.post("/enroll", {"runner_name": "r1", "repo": "OWNER/REPO",
                                          "enrollment_token": "second-token-PLACEHOLDER"})
        assert code == 409 and body["error"] == "already_enrolled"
    finally:
        hub.close()


def test_heartbeat_cycle_and_revoke(tmp_path):
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.post("/enroll", {"runner_name": "r1", "repo": "OWNER/REPO",
                                          "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        hb_token = body["heartbeat_token"]
        # fresh heartbeat -> 200
        code, body = hub.post("/heartbeat", {"runner_name": "r1", "heartbeat_token": hb_token,
                                             "last_job_seen": "run-9", "disk_ok": True, "podman_ok": True})
        assert code == 200 and body["ok"] is True
        runner = hub.state.registry.find_runner("r1")
        assert runner["last_heartbeat"] is not None
        assert runner["last_job_seen"] == "run-9"
        # wrong token -> 401
        code, body = hub.post("/heartbeat", {"runner_name": "r1", "heartbeat_token": "nope"})
        assert code == 401 and body["error"] == "unknown_or_revoked_token"
        # revoke: subsequent heartbeats must 401 (mon-enroll-01)
        hub.state.with_registry(lambda reg: reg.revoke("r1") or True)
        code, body = hub.post("/heartbeat", {"runner_name": "r1", "heartbeat_token": hb_token})
        assert code == 401 and body["error"] == "unknown_or_revoked_token"
    finally:
        hub.close()


def test_image_state_rides_the_heartbeat_over_http(tmp_path):
    """The whole path, because the distinction is made at the JSON boundary.

    The registry's sentinel is only meaningful if the SERVER reads the body
    presence-aware — a body whose image keys are missing must not clear the
    stored ref, and a body that sends null must. Doing this at the registry
    alone would leave the decision to `data.get(key)`, which returns None for
    both and would silently pick "clear" for every poster that says nothing.
    """
    hub = HubFixture(tmp_path)
    ref = "ghcr.io/owner/repo/devgate-coherence@sha256:" + "a" * 64
    try:
        code, body = hub.post("/enroll", {"runner_name": "r1", "repo": "OWNER/REPO",
                                          "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        hb_token = body["heartbeat_token"]

        # Converged, as runner-heartbeat.sh posts it.
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "disk_ok": True, "podman_ok": True,
            "image_digest": ref, "image_reason": None})
        assert code == 200, body
        runner = hub.state.registry.find_runner("r1")
        assert runner["image_digest"] == ref
        assert runner["image_reason"] is None

        # A body that says nothing about images (an older helper on the host).
        code, body = hub.post("/heartbeat", {"runner_name": "r1", "heartbeat_token": hb_token,
                                             "disk_ok": True, "podman_ok": True})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["image_digest"] == ref, \
            "an omitted image field cleared a converged host's ref"

        # The host loses its image: explicit null plus the reason.
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "image_digest": None, "image_reason": "podman not on PATH"})
        assert code == 200, body
        runner = hub.state.registry.find_runner("r1")
        assert runner["image_digest"] is None, \
            "a host that reported no image kept showing a stale ref"
        assert runner["image_reason"] == "podman not on PATH"

        # Rootless is a separate measured Podman capability, not inferred from
        # podman_ok. An older spoke omission preserves the last measurement.
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "podman_ok": True, "podman_rootless": True})
        assert code == 200, body
        runner = hub.state.registry.find_runner("r1")
        assert runner["podman_ok"] is True and runner["podman_rootless"] is True
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "podman_ok": True})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["podman_rootless"] is True
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "podman_ok": True, "podman_rootless": False})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["podman_rootless"] is False
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "podman_rootless": "false"})
        assert code == 400 and "podman_rootless" in body["detail"], body
    finally:
        hub.close()


def test_image_pin_divergence_rides_the_heartbeat_presence_aware(tmp_path):
    """img-cycle-05's host field, same boundary rule as the other image fields:
    omitted leaves the last report alone, null clears it. And it is size-capped
    — a 60 KB string belongs in no GitHub issue body."""
    hub = HubFixture(tmp_path)
    pin = ("served ghcr.io/o/r/devgate-coherence:main is sha256:" + "b" * 64 +
           " but the record is sha256:" + "a" * 64 + " — a re-pin is due")
    try:
        code, body = hub.post("/enroll", {"runner_name": "r1", "repo": "OWNER/REPO",
                                          "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        hb_token = body["heartbeat_token"]

        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "image_pin_divergence": pin})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["image_pin_divergence"] == pin

        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["image_pin_divergence"] == pin, \
            "an omitted pin field cleared a live divergence"

        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "image_pin_divergence": None})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["image_pin_divergence"] is None

        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "image_pin_divergence": "x" * 2000})
        assert code == 400, body
        assert "image_pin_divergence" in body.get("detail", ""), body
    finally:
        hub.close()


def test_fleet_scan_state_rides_the_heartbeat_over_http(tmp_path):
    """The same three-way distinction for the sweep's report (secret-scan-07),
    through the same boundary and for the same reason: `data.get("scan_state")`
    alone returns None for both "says nothing" and "says null", so a poster that
    never mentions scanning would silently clear a real report."""
    hub = HubFixture(tmp_path)
    scan = {"repos": [{"name": "alpha", "state": "findings", "reason": None,
                       "scope": "all", "scanned_at": "2026-09-24T00:00:00Z",
                       "findings": 1, "uncovered": 0}], "unreadable": None}
    try:
        code, body = hub.post("/enroll", {"runner_name": "r1", "repo": "OWNER/REPO",
                                          "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        hb_token = body["heartbeat_token"]

        # A swept host, as runner-heartbeat.sh posts it.
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "disk_ok": True, "podman_ok": True, "scan_state": scan})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["scan_state"] == scan

        # A body that says nothing about scanning (an older helper).
        code, body = hub.post("/heartbeat", {"runner_name": "r1", "heartbeat_token": hb_token,
                                             "disk_ok": True, "podman_ok": True})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["scan_state"] == scan, \
            "a body that never mentioned scanning cleared the host's report"

        # The report is gone on the host: explicit null, which must clear it to
        # unknown rather than leave the superseded verdict reading as swept.
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "scan_state": None})
        assert code == 200, body
        assert hub.state.registry.find_runner("r1")["scan_state"] is None, \
            "a host with no report kept showing a stale sweep"

        # An unreadable report is not an empty fleet.
        unreadable = {"repos": [], "unreadable": "JSONDecodeError: Expecting value"}
        code, body = hub.post("/heartbeat", {
            "runner_name": "r1", "heartbeat_token": hb_token,
            "scan_state": unreadable})
        assert code == 200, body
        runner = hub.state.registry.find_runner("r1")
        assert runner["scan_state"] == unreadable
        from hub.registry import scan_state_unknown
        assert scan_state_unknown(runner) is True, \
            "a host whose report would not parse counted as swept"
    finally:
        hub.close()


def test_health_endpoint_shape(tmp_path):
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.get("/health")
        assert code == 200
        for key in ("ok", "last_poll_at", "last_alert_at", "registered_runners",
                    "uptime_sec", "polling_enabled", "poll_interval_sec"):
            assert key in body, f"missing {key}"
        assert body["ok"] is True
        assert body["registered_runners"] == 0
    finally:
        hub.close()


def test_health_registered_runners_excludes_revoked(tmp_path):
    """Hygiene: /health's count must agree with what the hub ACTS on. The
    monitor skips rows where `enrolled` is falsy, so a revoked runner that
    still counts in registered_runners makes the health page promise
    monitoring the hub will never perform — an operator triaging an outage
    sees a count of reporters that includes ghosts. (The registry keeps
    revoked rows for audit; the count is the live set, like everywhere
    else.)"""
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.post("/enroll", {
            "runner_name": "r1", "repo": "OWNER/REPO", "labels": ["devgate"],
            "host_alias": "monitor-hub", "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 200, body
        hb_token = body["heartbeat_token"]
        code, body = hub.get("/health")
        assert body["registered_runners"] == 1
        code, body = hub.post("/revoke", {
            "runner_name": "r1", "heartbeat_token": hb_token})
        assert code == 200, body
        _, body = hub.get("/health")
        assert body["registered_runners"] == 0, \
            "a revoked runner still counted — /health advertises monitors " \
            "the hub does not run (the monitor filters enrolled)"
        # the row survives for audit; only the count excludes it
        rows = hub.state.registry.runners()
        assert any(r.get("name") == "r1" and not r.get("enrolled") for r in rows), \
            "revoke must keep the row (audit) while the count drops it"
    finally:
        hub.close()


def test_enroll_rejects_a_whitespace_wrapped_name(tmp_path):
    """Hygiene: the duplicate window the hub-outage runbook warns about is
    closed only against the EXACT name. The spoke derives RUNNER_NAME from
    `hostname`; a copy-paste that carries a trailing space (or any stray
    surrounding whitespace) produced a second live row for the same physical
    host — both heartbeating, both counted by /health, and the monitor
    alerting twice for one fault. Case is NOT rejected: the name is part of
    the heartbeat credential pairing, and a case fold would silently merge
    two hosts an operator named apart. The refusal is 400 rather than a
    silent trim because the spoke freezes the name it sent into its env
    file (runner-enroll.sh writes RUNNER_NAME= verbatim); a hub that
    trimmed on ingest would store a name the helper keeps heartbeating
    against — every heartbeat 401, forever. Bad names are refused where
    they are cheap to fix: at enrollment, loudly, before anything persists."""
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.post("/enroll", {
            "runner_name": "spoke-a ", "repo": "OWNER/REPO", "labels": ["devgate"],
            "host_alias": "host-a", "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 400 and body["error"] == "bad_request", (
            f"a name with a trailing space enrolled (code {code}) — one host, "
            "two spellings, duplicate live rows and double alerts")
        # The clean spelling then enrolls fine, and nothing was half-written:
        assert len(hub.state.registry.runners()) == 0
        code, body = hub.post("/enroll", {
            "runner_name": "spoke-a", "repo": "OWNER/REPO", "labels": ["devgate"],
            "host_alias": "host-a", "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 200, body
    finally:
        hub.close()


def test_enroll_rejects_a_non_string_name_400_not_500(tmp_path):
    """The whitespace guard calls .strip() on the name, and JSON lets a
    buggy client send a number where a string belongs. The hub answers 400
    for a malformed request; it must not answer with a traceback."""
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.post("/enroll", {
            "runner_name": 123, "repo": "OWNER/REPO",
            "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 400 and body["error"] == "bad_request", (
            f"non-string runner_name got {code} {body}")
    finally:
        hub.close()


def test_load_enrollment_tokens_refuses_an_unexpanded_placeholder(tmp_path, capsys):
    """The live hub's registry carried '$NEW' as a VALID enrollment token
    (measured 2026-09-26): the operator's minting command was single-quoted
    somewhere, the variable reached the env drop-in unexpanded, and
    hub.main's startup loop loaded any non-empty string as a credential.
    A placeholder is a PREDICTABLE enrollment token — anyone who has read
    the runbook's <tok> shape can enroll. Refused at load with a loud log
    (never the value: a near-miss token may be real); the valid tokens in
    the same env still load — one typo must not cost the fleet monitoring."""
    from hub.main import load_enrollment_tokens
    from hub.registry import Registry

    reg = Registry(str(tmp_path / "runners.json"))
    accepted = load_enrollment_tokens(reg, "$NEW, real-token-aaaaaaaaaaaaaaaa")
    stored = reg._data["enrollment_tokens"]
    assert "$NEW" not in stored, "an unexpanded placeholder became a live credential"
    assert "real-token-aaaaaaaaaaaaaaaa" in stored
    assert accepted == ["real-token-aaaaaaaaaaaaaaaa"]
    captured = capsys.readouterr()
    noisy = captured.out + captured.err
    assert "REJECTED" in noisy, "the refusal was silent — a typo'd token must be loud"
    assert "$NEW" not in noisy, "the refused value must not be logged"


def test_startup_prunes_a_placeholder_a_previous_load_let_in(tmp_path):
    """The env-path refusal alone cannot heal a hub that already stored the
    placeholder — the live registry measured '$NEW' in enrollment_tokens
    under the old loader, and it would ride the volume across restarts.
    Startup prunes stored tokens that are not mint-shaped, and stays quiet
    (no spurious log) when there is nothing to prune."""
    from hub.main import load_enrollment_tokens
    from hub.registry import Registry

    reg = Registry(str(tmp_path / "runners.json"))
    reg.add_enrollment_token("$NEW")          # what the old loader persisted
    reg.add_enrollment_token("keeper-token-aaaaaaaaa")
    load_enrollment_tokens(reg, "")           # restart with nothing new
    stored = reg._data["enrollment_tokens"]
    assert "$NEW" not in stored, "the placeholder survived a restart"
    assert "keeper-token-aaaaaaaaa" in stored
    # nothing left to prune: a second startup must not re-log
    assert load_enrollment_tokens(reg, "keeper-token-aaaaaaaaa") == \
        ["keeper-token-aaaaaaaaa"]


def test_load_enrollment_tokens_loads_valid_ones_verbatim(tmp_path):
    """Negative control for the guard above: minted shapes (hex, urlsafe)
    pass untouched, surrounding whitespace from line-wrapped drop-ins is
    stripped, and empty entries from trailing commas are skipped — the
    placeholder check must not eat real tokens."""
    from hub.main import load_enrollment_tokens
    from hub.registry import Registry
    from hub import tokens

    minted = tokens.mint_token()
    reg = Registry(str(tmp_path / "runners.json"))
    accepted = load_enrollment_tokens(reg, f" {minted} , , ")
    assert accepted == [minted]
    assert reg._data["enrollment_tokens"] == [minted]


def test_health_reports_polling_state_for_watchdogs(tmp_path):
    """A spoke watchdog must not read "no PAT configured" as "hub is dead".

    last_poll_at is null in two very different situations: polling disabled
    (never set) and the poll loop wedged (set, then stopped advancing).
    polling_enabled is what separates them, and poll_interval_sec is what
    lets a watcher size its staleness threshold without hardcoding one.
    """
    hub = HubFixture(tmp_path)
    try:
        # No poll thread in the fixture -> polling disabled, null is by design.
        code, body = hub.get("/health")
        assert code == 200
        assert body["polling_enabled"] is False
        assert body["last_poll_at"] is None
        assert body["poll_interval_sec"] > 0

        # Simulate a completed cycle: the timestamp must advance.
        hub.state.polling_enabled = True
        hub.state.note_poll()
        code, body = hub.get("/health")
        assert body["polling_enabled"] is True
        assert body["last_poll_at"] is not None, "note_poll did not advance /health"
    finally:
        hub.close()


def test_unknown_path_404(tmp_path):
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.get("/nope")
        assert code == 404 and body["error"] == "not_found"
    finally:
        hub.close()


def main() -> int:
    import inspect
    import tempfile
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            with tempfile.TemporaryDirectory() as td:
                if "tmp_path" in inspect.signature(fn).parameters:
                    fn(Path(td))
                else:
                    fn()
            print(f"  ok   {name}")
        except AssertionError as exc:
            failed += 1
            print(f"  FAIL {name}: {exc}")
        except Exception as exc:
            failed += 1
            print(f"  ERROR {name}: {type(exc).__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())


def test_enroll_records_platform_and_defaults_to_linux(tmp_path):
    """A Windows spoke must be distinguishable from a Linux host with broken podman.

    Linux spokes report `podman_ok` on every heartbeat. A Windows spoke has no
    podman at all, so its `podman_ok` is null forever — and null there reads as
    a degraded Linux host unless the platform was recorded at enrollment. This
    locks both halves: an explicit platform is stored, and a spoke written
    before the field existed keeps meaning linux.
    """
    hub = HubFixture(tmp_path)
    try:
        hub.state.registry.add_enrollment_token("win-token-PLACEHOLDER")
        code, body = hub.post("/enroll", {
            "runner_name": "win1", "repo": "OWNER/REPO", "labels": ["windows"],
            "host_alias": "ci-host-a", "platform": "windows",
            "enrollment_token": "win-token-PLACEHOLDER"})
        assert code == 200, body

        # legacy shape: no platform key at all
        code, body = hub.post("/enroll", {
            "runner_name": "lin1", "repo": "OWNER/REPO", "labels": ["devgate"],
            "host_alias": "ci-host-a", "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 200, body

        win = hub.state.registry.find_runner("win1")
        lin = hub.state.registry.find_runner("lin1")
        assert win["platform"] == "windows"
        assert lin["platform"] == "linux"
    finally:
        hub.close()


def test_enroll_rejects_unknown_platform(tmp_path):
    """An unknown platform is refused, not stored.

    Storing it would create a third value the fleet views do not handle, and the
    failure would surface much later as a host that renders as neither platform.
    The enrollment token must also survive the rejection: a bad platform is a
    caller error, not a consumed credential.
    """
    hub = HubFixture(tmp_path)
    try:
        code, body = hub.post("/enroll", {
            "runner_name": "bad1", "repo": "OWNER/REPO", "platform": "plan9",
            "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 400, body
        assert body["error"] == "bad_request"
        assert hub.state.registry.find_runner("bad1") is None

        # token was not consumed by the rejected attempt
        code, body = hub.post("/enroll", {
            "runner_name": "ok1", "repo": "OWNER/REPO",
            "enrollment_token": "test-enroll-token-PLACEHOLDER"})
        assert code == 200, body
    finally:
        hub.close()


def test_windows_heartbeat_keeps_podman_null(tmp_path):
    """A Windows spoke heartbeats with disk_ok and no podman reading.

    The hub must accept the body and leave podman_ok null rather than inventing
    a value — that null is the platform fact, and the platform field is what
    stops it being read as breakage.
    """
    hub = HubFixture(tmp_path)
    try:
        hub.state.registry.add_enrollment_token("win-token-PLACEHOLDER")
        code, body = hub.post("/enroll", {
            "runner_name": "win1", "repo": "OWNER/REPO", "labels": ["windows"],
            "host_alias": "ci-host-a", "platform": "windows",
            "enrollment_token": "win-token-PLACEHOLDER"})
        assert code == 200, body
        hb = body["heartbeat_token"]

        code, body = hub.post("/heartbeat", {
            "runner_name": "win1", "heartbeat_token": hb,
            "disk_ok": True, "podman_ok": None, "last_job_seen": "job-42"})
        assert code == 200, body

        runner = hub.state.registry.find_runner("win1")
        assert runner["disk_ok"] is True
        assert runner["podman_ok"] is None
        assert runner["platform"] == "windows"
        assert runner["last_heartbeat"] is not None
    finally:
        hub.close()

