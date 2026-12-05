# Runner Monitor — monitor-hub Deployment Runbook

> The gate suite that must pass before a hub goes live, and the steps that must
> happen **on the monitor-hub machine** because they involve secrets.
>
> **Nothing in this repository is a secret.** Every token below is minted on
> the hub machine, written to a `chmod 600` file, and never committed. This
> repo is public; treat a committed token as a leaked token.

## Overview

The runner monitor is a **hub-and-spoke** service. One small stdlib-only
Python hub runs on a single host — the *monitor-hub machine* — and every DevGate
self-hosted runner *reports to it*. No runner connects to any other runner.

`monitor-hub` is the role, not a hostname: the shipped quadlet and examples use
it wherever a real host or alias belongs. Substitute your own machine's name
and address as you deploy.

There are two independent evidence channels (`mon-channels-01`):

| Channel | Direction | Detects |
| --- | --- | --- |
| **GitHub API polling** | hub → GitHub REST | runner offline, stalled queue, red gate on a watched branch, overdue drift scan |
| **Spoke heartbeats** | runner → hub `/heartbeat` | spoke stale past two heartbeat intervals, disk/podman unhealthy |

Either channel alone is sufficient. A repo whose runner has never sent a
heartbeat is still watched API-side (`mon-channels-01`, "unenrolled runner
still watched").

**What ships in this repo:** hub source (`hub/`), its Containerfile + quadlet
template (`templates/runner-monitor/`), `scripts/runner-enroll.sh`, the
registry JSON schema + a redacted example, tests, and this runbook.

**What happens only on the hub machine:** the volume, the GitHub PAT, the
enrollment tokens, the listen port and firewall rule, linger, and starting the
quadlet. That is the whole point of `mon-monitor-hub-01`: a bare hub machine
plus this runbook must be enough, with no step reading a secret from the repo.

## Quick Reference

| # | Step | Where | Failure means |
| --- | --- | --- | --- |
| 1 | Build the hub image; pin the base digest | hub machine | Abort; nothing is running yet |
| 2 | Create the persistent volume | hub machine | Registry + alert log vanish on recreate — re-enrollment needed |
| 3 | Mint the fine-grained PAT → `chmod 600` secrets env file | hub machine | Hub polls with no auth: every check 401s, alerts never fire |
| 4 | Mint enrollment tokens → `chmod 600` secrets env file | hub machine | No runner can enroll (`401 unknown_or_revoked_token`) |
| 5 | Choose the listen port; add the firewall rule for **that port only** | hub machine | Hub reachable from anywhere, or not at all |
| 6 | `loginctl enable-linger $USER` | hub machine | Hub dies at logout; heartbeats stop being collected |
| 7 | Install the quadlet, `daemon-reload`, start | hub machine | Hub absent; dead-man switch (step 8) is your only signal |
| 8 | Verify `/health`; enable the dead-man workflow | hub machine + repo | A silently dead hub looks identical to a quiet fleet |
| 9 | Enroll each spoke with `runner-enroll.sh` | spoke machine | Runner invisible to the hub until it heartbeats |

## Why each step exists

### Secrets hygiene — `mon-registry-01`

`runners.json` and `alerts/*.jsonl` are **instance state**. They live on the
hub's volume and are never committed; the repo carries only the schema
(`hub/schema/runners.schema.json`) and a placeholder example. No committed file
may contain host IPs, credentialed hostnames, tokens, or live runner data.

The `.gitignore` already blocks the common accidents:

```
runners.json
alerts/*.jsonl
.devgate-heartbeat.env
```

That is a backstop, not a license: the token files below live outside the repo
(`~/.config/containers/devgate-heartbeat-<name>.env`, `~/.config/systemd/user/…`)
precisely so no `git add` can reach them.

### Firewall — explicit bind, never `0.0.0.0` (enforced, fail-closed)

`hub/config.py` defaults `bind_host` to **`127.0.0.1`**, and the server
boundary **enforces** the local-only contract (mon-local-01,
`hub/bind_policy.py`): wildcard binds (`0.0.0.0`, `::`, `*`), public/global
addresses, and unresolvable names are refused with a named reason **before
any socket opens**. A LAN address binds only inside an explicitly configured
`HUB_ALLOWED_LAN_RANGES`, and every DNS answer must be allowed.

A containerized deployment therefore binds the hub to a **specific local
address** — the container's tailnet/LAN address — with that address's range
listed in `HUB_ALLOWED_LAN_RANGES`, and publishes the port from there. The
deployed fleet quadlet was updated to exactly this shape on 2026-12-05
(`HUB_BIND_HOST=10.0.2.100` — slirp4netns' deterministic container address —
with `HUB_ALLOWED_LAN_RANGES=10.0.2.0/24`; PublishPort unchanged), verified
live: `/health` serves 200 through both the loopback and tailscale published
paths and the in-container listener is the specific address, not a wildcard.
The host firewall remains the backstop: open the hub port to enrolled runner
hosts only, never the internet.

### No TLS in-repo — bind to a private network

The hub's endpoints are **plain HTTP**, and `runner-enroll.sh` posts bearer
tokens over that connection. There is no TLS in this repository. That is
acceptable **only** on a private network you control (e.g. a tailnet or an
isolated LAN segment) — the firewall rule above is what makes it acceptable,
not the protocol.

Before you expose the hub beyond such a network, terminate TLS in front of it
(a reverse proxy with a real certificate) and point every spoke's `--hub-url`
at the `https://` endpoint. A bearer token sent over plain HTTP on an untrusted
segment is sniffable and replayable; this is a deployment decision the runbook
cannot make for you.

### Token verifiers are hashed at rest

`runners.json` stores a **salted hash** (`sha256:<hex>`) of each heartbeat
token, never the token value itself, and revocation clears the stored
verifier. The per-registry salt lives in the registry file; verification
hashes the presented token with the salt and compares via
`hmac.compare_digest`. A registries file written by an older hub (plaintext
`heartbeat_token`) is **upgraded on load**: the value is hashed in memory and
the next save persists only the hash — existing runners keep working with no
re-enrollment. The plaintext token leaves the hub exactly once, in the
`/enroll` response, and `runner-enroll.sh` writes it straight to the 0600 env
file without printing it.

This is still instance state on the hub volume, never committed
(`mon-registry-01` honored) — hashing bounds the blast radius of a volume
read; it does not make the volume safe to share.

### Installation-token lifetime — opt-in daemon file

The monitor's expiry-aware consumer path is opt-in. Set
`HUB_GITHUB_TOKEN_FILE` to the token file; the shipped optional mount exposes
the operator file at `/run/secrets/devgate-hub/token.env` inside the hub. Its
file-mode entries are:

```
GITHUB_TOKEN=<opaque installation credential>
GITHUB_TOKEN_EXPIRES_AT=<RFC3339 timestamp>
```

The hub reads the file through `hub/monitor.py` and
`hub/github_client.py`; the producer wrapper is
`templates/runner-monitor/hub-token-refresh.sh`. A fresh readable file is healthy. A read failure before
the known expiry may retain the cached credential only with degraded health;
expiry, missing or malformed metadata, and a read failure after expiry refuse
authenticated requests. `/health` exposes the state and expiry metadata, never
the credential value. Existing callers that do not configure the daemon file
continue to use the static `GITHUB_TOKEN` environment mode.

The optional producer service and timer are
`templates/runner-monitor/devgate-hub-token-refresh.service` and
`templates/runner-monitor/devgate-hub-token-refresh.timer`. The producer mints
and validates a successor from the same result, preserves required metadata,
and atomically replaces a mode-600 complete file on a 30-minute cadence for a
one-hour credential. The optional directory mount is
`templates/runner-monitor/devgate-hub.container.d/10-token-file.mount.conf`.
The producer command is supplied through `HUB_TOKEN_REFRESH_MINT_COMMAND`; it
must print exactly one JSON object to stdout (the token is intentionally present
in that object), with no additional diagnostic or credential output:

```
{"token":"<opaque installation credential>","expires_at":"<RFC3339 timestamp>"}
```

For the shipped user-unit layout, install the wrapper as
`~/.config/containers/hub-token-refresh.sh`, the service and timer as
`~/.config/systemd/user/devgate-hub-token-refresh.service` and
`~/.config/systemd/user/devgate-hub-token-refresh.timer`, and create the
credential directory at `~/.config/devgate-hub/credentials`. Initialize
`token.env` before enabling the timer with the required keys, owned by the
service's configured container owner `999:999`, and mode 600. The credential
directory itself must also be owned by `999:999` and mode 700; this lets the
rootless container user traverse it while keeping other users out. When the
optional mount is used, both ownership and traversal restrictions must remain
intact. The wrapper's default destination is
`$HOME/.config/devgate-hub/credentials/token.env` and it preserves all other
non-secret lines in the initialized file.
This runbook documents the interface and controls; it does not authorize
credential minting, timer installation, host deployment, live soak, rollout,
or release.

### Request size cap

JSON endpoints accept bodies up to `HUB_MAX_BODY_BYTES` (default 1 MiB).
A `Content-Length` above the cap is rejected with `413 body_too_large`
**before** any read — an unauthenticated request cannot force an unbounded
buffer even if the bind is widened beyond loopback.

### Linger

The hub runs as a **user** quadlet (`WantedBy=default.target`). Without
`loginctl enable-linger $USER` the user systemd instance is torn down when you
log out, and the hub stops. This is the single most common way a hub "works on
my machine" and is dead by morning.

### Rotation

Enrollment tokens are **one-time** — the hub consumes one on a successful
`/enroll`. Heartbeat tokens are **per-runner and revocable**. To rotate the
GitHub PAT, replace the value in `devgate-hub.secrets.env` and restart the unit. Treat
the PAT as fleet-wide read access: it is the highest-value secret here, which
is why the hub is monitor-only (see Q3 below).

## Deployment steps (run these ON the hub machine)

### 1. Build the image and pin the base digest

**Build from a checkout that is current with `origin/main`.** The
`Containerfile` copies the whole `hub/` package into the image
(`COPY hub/ ./hub/`), so whatever tree you build from *is* the hub you deploy —
there is no version pin inside the image and nothing at run time compares the
image to the repo. A stale clone therefore ships an old hub silently. This is
not hypothetical: on 2026-11-08 a hub image was built from a checkout 268
commits behind, which predated `hub/services.py`, and the deployed hub lost
`GET /services` while `/health` stayed green; every CI job that resolves a
service from the fleet failed the next day (recorded in `infra-info`
`ci-fleet/service-discovery.md`).

```bash
cd /path/to/DevGate-Agentic-Framework
git fetch origin && git checkout main && git merge --ff-only origin/main
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" \
  || { echo "refusing to build the hub from a stale checkout" >&2; exit 1; }
podman build -t devgate-hub:local -f templates/runner-monitor/Containerfile .
```

**Build from an exported tree, not a working directory, when the hub is
production.** `git archive` guarantees the build context carries no untracked or
locally modified file that the repo does not have:

```bash
git archive --format=tar HEAD hub templates/runner-monitor/Containerfile \
  | tar -x -C /tmp/hub-build
test -f /tmp/hub-build/hub/services.py || { echo "archive is incomplete" >&2; exit 1; }
cd /tmp/hub-build && podman build -t devgate-hub:canary -f templates/runner-monitor/Containerfile .
```

**Canary before promoting.** Build once, run the new image on an alternate
loopback port against a **copy** of the volume (`podman volume create …` then
`podman volume cp devgate-hub-data …` — not the live volume), verify `/health`,
`/services` and every service CI depends on, then promote by tag swap with the
old image kept as a rollback tag. A `podman run` with no `-e` and no volume is
not the deployed hub: it needs the quadlet's env (`HUB_MONITOR_ONLY`, the
enrollment and GitHub tokens) and the `/data` volume, or it exercises a
different configuration.

The `Containerfile` uses `FROM python:3.12-slim`. House standard is to **pin a
digest once you have validated a tag** — replace the tag with
`python:3.12-slim@sha256:<digest>` after you have built and run it once. There
are no `pip install` steps; the hub is stdlib-only, which keeps the image small
and the supply chain short.

### 2. Create the persistent volume

```bash
podman volume create devgate-hub-data
```

The quadlet's `Volume=devgate-hub-data:/data` mounts it. `runners.json` and
`alerts/` are created on first start. If you lose this volume you lose the
registry — recovery is re-enrolling every spoke, which is cheap but manual.

### 3. Mint the GitHub PAT and write the secrets env file

Create a **fine-grained** personal access token with, per watched repo:

- **Actions: read** — runner status, queued runs, check-runs, workflow runs
- **Issues: write** — file and comment on alert issues

Write it to the file the shipped quadlet declares via
`EnvironmentFile=-%h/.config/containers/systemd/devgate-hub.secrets.env` (a
RAW env file read by the unit — not a `.container.d/` drop-in, which is an
INI fragment), and lock it down:

```bash
cat > ~/.config/containers/systemd/devgate-hub.secrets.env <<'EOF'
GITHUB_TOKEN=<your-fine-grained-PAT>
HUB_ENROLLMENT_TOKENS=<tok1>,<tok2>
EOF
chmod 600 ~/.config/containers/systemd/devgate-hub.secrets.env
```

`HUB_ENROLLMENT_TOKENS` is a comma-separated list; mint one per spoke you intend
to enroll so each can be consumed independently and revoked by removal:

```bash
python3 -c 'import secrets; print(secrets.token_hex(24))'   # one token per spoke
```

Mint, then replace `<tok1>`/`<tok2>` in the file above — the hub **refuses**
entries that are not mint-shaped (16+ of `[A-Za-z0-9_-]`) and says so on stderr,
because an unexpanded `$variable` or a pasted placeholder is a *predictable*
credential anyone who has read this file could enroll with. A placeholder
already stored by an older hub is pruned at the next restart.

Without `GITHUB_TOKEN` the hub still serves heartbeats but every API check is
skipped — it logs loudly rather than passing silently.

### 4. Choose the port and firewall it

The default is **8443**. Publish it in the quadlet (`PublishPort=8443:8443` is
already set) and open the host firewall to enrolled runner hosts only. If you
change the port, change it in **both** the quadlet and every spoke's hub URL.

### 5. Enable linger

```bash
loginctl enable-linger "$USER"
```

### 6. Install the quadlet and start it

```bash
cp templates/runner-monitor/devgate-hub.container \
   ~/.config/containers/systemd/devgate-hub.container
systemctl --user daemon-reload
systemctl --user start devgate-hub
systemctl --user status devgate-hub
podman logs devgate-hub
```

`LogDriver=k8s-file` is deliberate: rootless user journald is often absent on
hub hosts, which would leave service failures invisible.

### 7. Verify `/health` **and** `/services`

```bash
curl -s http://127.0.0.1:8443/health
curl -s http://127.0.0.1:8443/services
```

Expect from `/health`:

```json
{"ok": true, "last_poll_at": "…", "last_alert_at": null,
 "registered_runners": 0, "uptime_sec": 12.3,
 "polling_enabled": true, "poll_interval_sec": 60}
```

`last_poll_at` advancing is proof the API channel is live. `last_alert_at` is
`null` until the first alert — that is healthy, not broken. `polling_enabled`
is what tells a watchdog whether a `null` `last_poll_at` is by design; poll
once, then re-check that `last_poll_at` has moved before you trust the hub.

Expect from `/services` (`mon-svcdisco-01`):

```json
{"ok": true, "count": N, "services": {…}}
```

Both, not just one. `/health` answers from the heartbeat/poll loop; `/services`
reads the service map through a *separate* module, so an image built from a
tree without `hub/services.py` serves a perfectly healthy `/health` and returns
**404** for `/services`. CI resolves Postgres/NATS/Redis endpoints through
`/services` and fails closed, so a missing route is an outage that no liveness
check will show. Check both endpoints after every image rebuild, and again
after a host migration. Also resolve the services CI depends on, not just the
map:

```bash
curl -fsS http://127.0.0.1:8443/services/<service>   # must show "resolved": true
```

A rising `uptime_sec` is the other thing to read: it proves the process that
answers `/health` is the one that started, not a stale container. Note that the
unit is `Restart=always`, so `systemctl --user restart` can produce two
stop/start pairs within the same minute — judge a restart by
`ActiveEnterTimestamp` and the container's `StartedAt`, not by "Up N seconds".

**Known gap (2026-11-09): neither automated probe checks `/services`.** Both
`scripts/hub-watchdog.sh` (the spoke-side dead-man switch) and
`.github/workflows/hub-health-probe.yml` verify `/health` only, and that is why
the 2026-11-08 rebuild went unnoticed for a day — the watchdog stayed green
while discovery was dead. Widening them is a deliberate change, not a drive-by:
every enrolled spoke runs the watchdog against one hub URL, so requiring
`/services` there would also red the kept-as-rollback workstation-a hub, which predates
the route. The proposal is a `--require-services` flag that the fleet's spokes
opt into once every hub they point at serves it; until then the check is manual.

### 8. Enable the dead-man switch

The dead-man switch is spoke-side: each spoke's `devgate-watchdog-<name>.timer`
is installed during enrollment and fails its unit when the hub stops
monitoring (`mon-deadman-01`). Nothing to enable here beyond step 9 — but read
**Dead-man switch** below, including its honest limits, before you rely on it.

## Enrolling a runner (run this ON the spoke)

```bash
scripts/runner-enroll.sh <hub-url> <enrollment-token> \
    --repo OWNER/REPO [--labels devgate] [--host-alias HOST] [--interval 300]
```

The script:

1. `POST /enroll` with the runner's identity and the one-time token.
2. On `200`, captures the per-runner `heartbeat_token` from the response.
3. Writes `~/.config/containers/devgate-heartbeat-<name>.env` **`chmod 600`**
   containing `HUB_URL`, `RUNNER_NAME`, `HEARTBEAT_TOKEN`, `LAST_JOB_SEEN`, and
   installs `~/.config/containers/devgate-heartbeat.sh` — the shared helper that
   reads `df` and `podman info` and posts to `/heartbeat`.
4. Installs `devgate-hb-<name>.service` and `devgate-hb-<name>.timer` under
   `~/.config/systemd/user/`, then enables and starts the timer.

Every unit and env file is named for the runner (`devgate-hb-<name>`,
`devgate-watchdog-<name>`, `devgate-heartbeat-<name>.env`), so several runners
can share one host. If two `--runner-name` values sanitize to the same unit name
(`ci runner` and `ci/runner`), the second enroll is **refused** rather than
silently handed the first runner's token.

Re-running enroll for an identity that is already registered is a no-op on the
hub side; the script keeps the existing heartbeat token path and re-installs the
timer. Enabling an already-enabled timer is harmless.

**Revoking** (spoke being retired, or a token you believe is compromised):

```bash
scripts/runner-enroll.sh --revoke <hub-url> <heartbeat-token> <runner-name>
```

This posts `/revoke`, which deletes the heartbeat token and marks the runner
`enrolled: false`; subsequent heartbeats get `401`. It then stops and removes
the local timer and the token file.

## Dead-man switch — how a dead hub gets noticed

The hub cannot report its own death, and a GitHub-scheduled workflow cannot
report its own absence. So the check runs on the machines that are still alive
when the hub is not: **the spokes**. Every spoke installs
`devgate-watchdog-<name>.timer` during enrollment (no extra step — see
`scripts/runner-enroll.sh`), which fetches the hub's `/health` on a timer and
**fails its own systemd unit** when the hub has stopped monitoring.

The signal is local and deliberate: `devgate-watchdog-<name>.service` in
`failed` state on each spoke.

```bash
systemctl --user status devgate-watchdog-<name>   # on any spoke
journalctl --user -u devgate-watchdog-<name> -n 50
```

**Why local-only.** There is no GitHub issue and no token on the spoke. A
spoke is a runner host, not a paging service; giving every spoke an
`issues:write` token to report a down hub would widen the blast radius of the
fleet's credentials far more than the failure it detects. Wire the failed unit
into whatever alerting you already run — `systemd` state is visible to any
external monitor — and the notification path stays yours.

**What the watchdog distinguishes.** `last_poll_at` is `null` in two opposite
situations, and the watchdog does not conflate them:

| Hub state | `/health` says | Watchdog |
| --- | --- | --- |
| Polling disabled (no `GITHUB_TOKEN`) | `polling_enabled: false`, `last_poll_at: null` | **warns, exits 0** — nothing is being monitored, but nothing is broken |
| Poll loop wedged, or hub killing time | `polling_enabled: true`, `last_poll_at` stale | **fails (exit 1)** after `max(5 × poll interval, 300s)` |
| Hub just started | `polling_enabled: true`, `last_poll_at: null`, low `uptime_sec` | passes — a fresh hub has not had time to poll |
| Hub process gone / unreachable | no response | **fails (exit 1)** |

That first row is the honest rough edge: **a hub with no PAT is not being
watched by anyone.** The watchdog says so loudly rather than passing quietly,
but it cannot turn an unconfigured hub into a monitored one. If you have not
minted the PAT (step 3), the watchdog on every spoke will warn on every run.

**Manual probe.** `.github/workflows/hub-health-probe.yml` is the same verdict
logic as a `workflow_dispatch` button, for asking a hub about itself from the
GitHub UI. It is explicitly *not* a dead-man switch — it only runs when a human
runs it. It needs `HUB_URL` set as a repository **variable** (not a secret; a
hub URL is host detail, so it is not committed).

## Q1–Q3 — defaults, confirm before go-live

These are **config defaults in `hub/config.py`**, surfaced here for the owner to
confirm or override. They are deliberately not hardcoded into behavior.

| # | Question | Default | Override | Confirm |
| --- | --- | --- | --- | --- |
| Q1 | Alert channel | `github_issue` (`HUB_ALERT_CHANNEL`) | `null` = log-only | Is GitHub issues acceptable, or do you also need email/webhook? Email and webhook are **not wired in v1** — only the notifier interface exists. |
| Q2 | Heartbeat interval | 300 s / 5 min (`HUB_HEARTBEAT_INTERVAL_SEC`) | env, or `--interval` at enroll | Alerts fire after ~2 intervals (~10 min). Acceptable lag? |
| Q3 | Hub role | monitor-only (`HUB_MONITOR_ONLY=true`) | env | The hub does **not** register as a job runner. Keeping it monitor-only bounds the blast radius of the fleet-wide PAT. Opt in only deliberately. |

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `/health` unreachable from a spoke | host firewall rule missing, or the port differs between quadlet and spoke URL |
| `401 unknown_or_revoked_token` on enroll | token already consumed (they are one-time) or not in `HUB_ENROLLMENT_TOKENS` |
| `409 already_enrolled` | that `runner_name` is already registered; use `--revoke` first to re-enroll cleanly |
| No alerts ever, `last_poll_at` stale | `GITHUB_TOKEN` missing/expired, or PAT lacks `actions:read` |
| Alerts never appear as issues | PAT lacks `issues:write`, or the `devgate-monitor` label could not be created |
| Hub stops after logout | linger not enabled (`loginctl enable-linger $USER`) |

## Related

- [`templates/runner/README.md`](../templates/runner/README.md) — the
  self-hosted runner standard the spokes follow.
- [`templates/runner-monitor/Containerfile`](../templates/runner-monitor/Containerfile)
  and `devgate-hub.container` — the image and quadlet this runbook deploys.
- [`docs/RELEASE_GATE.md`](RELEASE_GATE.md) — the release gate suite.
