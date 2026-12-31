# Adding a Runner to an Existing Fleet

Use this when you already have runners on a host (a shared `dg-entrypoint.sh`,
a monitor-hub, existing quadlets) and you need to add the N+1th.

Do NOT fork the entrypoint — all runners on a host share one bind-mounted
`dg-entrypoint.sh`. Duplicating it creates a parallel maintenance surface.

## Scratch sweep (every lane)

Every lane mounts the shared sweep tool and sets the job-completed hook, so
orphaned build output is removed after each job instead of filling the
volume (the template carries both lines; see "Scratch sweep after every job"
in `self-hosted-runner.container`). Measured cause: 23 orphaned
`rustilio-rebuild-target-*` directories, 279 GB, on one lane.

Set `FRAMEWORK_CLONE_URL` to the clone URL of the framework repository that ships
`scripts/runner-scratch-sweep.sh`. Throughout the registration steps, `OWNER/REPO`
identifies the consumer repository whose jobs this runner will execute. Set
`RUNNER_UNIT` to its quadlet service name (for example, `devgate-runner-payments`);
the quadlet below uses the same name for its container.

```sh
git clone "${FRAMEWORK_CLONE_URL:?Set the framework repository clone URL}" ~/src/AIGGP-Agentic-Framework
# then in the lane's .container (the template already has these two lines):
#   Volume=/home/user001/src/AIGGP-Agentic-Framework/scripts:/usr/local/bin/scratch-sweep:ro
#   Environment=ACTIONS_RUNNER_HOOK_JOB_COMPLETED=/usr/local/bin/scratch-sweep/runner-scratch-sweep.sh
test -x ~/src/AIGGP-Agentic-Framework/scripts/runner-scratch-sweep.sh &&
  systemctl --user daemon-reload && systemctl --user restart "${RUNNER_UNIT:?Set the quadlet service name}"
```

Verify, by hand, on the lane:

```sh
podman exec "$RUNNER_UNIT" test -x /usr/local/bin/scratch-sweep/runner-scratch-sweep.sh &&
  podman exec "$RUNNER_UNIT" /usr/local/bin/scratch-sweep/runner-scratch-sweep.sh --dry-run --df
```

The tool removes only `rustilio-rebuild-target-*` and `aiggp-gates.*`
directories, skips anything a live process is using or modified in the last
30 minutes, and always exits 0 so a cleanup problem never masks a job's
own result.

## 1. Quadlet

Copy the base pattern from an existing runner quadlet on the host. Change:

| Field | Value |
|---|---|
| `ContainerName` | `devgate-runner-<project>` |
| `HostName` | `devgate-runner-<project>` |
| `RUNNER_NAME` | `<host>-<project>` |
| `RUNNER_LABELS` | `devgate` (plus extras if needed) |
| `REPO_URL` | `https://github.com/OWNER/REPO` |
| `Volume` | `devgate-runner-<project>-work:/_work` |
| `Mount` (entrypoint) | bind-mount the **shared** entrypoint, not a fork |

Place at `~/.config/containers/systemd/devgate-runner-<project>.container`.

### Image

The stock pinned image (`ghcr.io/actions/actions-runner@sha256:…`, Ubuntu 24.04,
passwordless sudo, node20/py3.12/git) is sufficient unless your gates need a
compiler or runtime not already in the base. Check whether the repo's CI
installs extra packages per run (`apt-get`, `pip install`, `go install`):
those are candidates for a custom Containerfile if they dominate run time.
Otherwise, stay on stock.

## 2. Token

Mint a one-time registration token:

```bash
gh api -X POST \
  repos/OWNER/REPO/actions/runners/registration-token \
  --jq .token | \
  { printf "RUNNER_TOKEN="; cat; printf "\n"; } \
  > ~/.config/containers/systemd/devgate-runner.secrets.env
chmod 600 ~/.config/containers/systemd/devgate-runner.secrets.env
```

The token is piped raw — it never enters argv, shell history, or stdout. Verify
the shape (`^[A-Za-z0-9_-]{20,}$`) and permissions (`600`) before daemon-reload.

The shipped quadlet declares
`EnvironmentFile=-%h/.config/containers/systemd/devgate-runner.secrets.env`
(see [`self-hosted-runner.container`](self-hosted-runner.container)) — the
command above writes exactly the file the unit reads, so the drop-in is
consumed as written. ONE canonical name everywhere (ci-sec-01): if you run a
second project on one host, rename the file AND edit the unit's
`EnvironmentFile=` line to match, in the same commit. That file is a RAW env
file read by
the unit — not a quadlet drop-in: `.container.d/*.conf` fragments are merged as
quadlet INI and expect `[Container]` / `Environment=` lines, so a bare
`RUNNER_TOKEN=` file placed there does not parse (the mechanism this walkthrough
used to describe). The leading `-` makes the file optional at unit-parse time;
the token stays in place for the lifetime of the runner, but durability comes
from the entrypoint's credential pre-seed, not from the token surviving a
restart.

## 3. Submodule transport

`.devgate` itself is a **local, untracked** tooling checkout
(`PREVENT-SUB-001` blocks committing it), so the runner must clone it into
`.devgate/` as a workflow/entrypoint step before any gate runs — there is no
`.gitmodules` entry to follow. The notes below apply to *other* submodules a
consumer repo legitimately tracks. For those, the URL in `.gitmodules` must be
reachable from inside the runner container:

- **Public submodule** → use HTTPS. Zero credential needed, no key mount.
  Example: `url = https://github.com/OWNER/REPO.git`
- **Private submodule** → use SSH with a per-repo deploy key. Create a
  read-only deploy key on the submodule repo, mount it into the container at
  `~/.ssh/id_ed25519` (or equivalent), and use the SSH URL in `.gitmodules`.

Inside the container, the host's default SSH key authenticates as ONE GitHub
identity — whatever the key was registered as. If the submodule repo is
different from the runner's repo, the SSH URL resolves the wrong identity and
the checkout fails. HTTPS avoids this entirely for public repos.

## 4. Start and verify

```bash
systemctl --user daemon-reload
systemctl --user start devgate-runner-<project>
systemctl --user status devgate-runner-<project>
```

Then:

```bash
# Runner should appear online
gh api repos/OWNER/REPO/actions/runners --jq '.runners[] | {name,status}'

# Logs should show "Listening for Jobs"
podman logs devgate-runner-<project>
```

## 5. Durability

On restart the shared entrypoint pre-seeds `/.runner`, `.credentials`, and
`.credentials_rsaparams` from the persistent work volume (`CFGDIR`). If these
exist, `config.sh` is skipped and the existing registration is reused. The
token env file is still needed at unit-parse time (see above) but its value
is not re-read after the first registration.

**Reused, not validated — an expired registration restores forever.** GitHub
expires the registration of a runner that has not connected recently, and a
spare that a scaler stops never connects. Because the entrypoint restores the
snapshot whenever the files exist, the dead registration comes back on every
start and the unit restart-loops (10 s, indefinitely) while still showing up as
`offline` — not `gone` — at `gh api .../actions/runners`. Measured 2026-11-13:
36 spare units across 18 lanes, one restart counter past 33,000. Re-register a
runner that keeps doing this:

```bash
gh api -X POST repos/OWNER/REPO/actions/runners/registration-token --jq .token \
  | awk '{print "RUNNER_TOKEN=" $0}' > <quadlet>.d/10-token.conf   # chmod 600
# write the KEY too: a bare token binds nothing and the unit dies on
# "RUNNER_TOKEN: unbound variable"
podman run --rm -v <work-volume>:/v docker.io/library/alpine:3 \
  sh -c 'rm -f /v/runner-config/.runner /v/runner-config/.credentials /v/runner-config/.credentials_rsaparams'
systemctl --user start devgate-runner-<project>
gh api repos/OWNER/REPO/actions/runners --jq '.runners[] | select(.name=="<name>") | .status'
```

Use the repo's **canonical** name (a renamed repo's old name redirects in the
API but 404s at registration), and check the token file after writing it: the
key present and the value length 29. Registration tokens are one-use.

Test with a graceful restart:

```bash
systemctl --user restart devgate-runner-<project>
# Runner should come back with the same runnerId
gh api repos/OWNER/REPO/actions/runners --jq '.runners[] | {name,id}'
```

## 6. Monitor enrollment (optional)

If the fleet has a monitor-hub:

```bash
scripts/runner-enroll.sh <hub-url> <enrollment-token> --repo OWNER/REPO
```

See `docs/runner-monitor-monitor-hub.md` for hub setup; the enrollment script
installs a heartbeat timer and a hub watchdog.

Enrollment also installs `devgate-imgcycle-<name>.timer`, the tick that keeps
the pinned evaluator image in the local store — but it does **not** start it
until the host is provisioned with `COHERENCE_IMAGE`,
`COHERENCE_IMAGE_MANIFEST_DIGEST` and `COHERENCE_PODMAN_STORE`. Add those three
lines to the runner's environment file and run enroll again to enable it.
**Before you choose the store value, decide which shape this fleet is** —
podman inside the runner container, or the host's socket bound into it — because
a cycle that fills a store the job cannot read reports success next to a gate
that SKIPs. `templates/runner/README.md` ("The evaluator image on a runner
host") gives both shapes, the `podman info` command that yields the right path,
and what each non-zero exit of the cycle means.

## 7. Private infra record

Machine-specific details — hostname, IP, volume layout, incident log — belong
in the operator's private infra repo. The public DevGate repo stays generic
by design. Add a section to the private fleet doc mirroring the existing
entries: runner name, repo, labels, quadlet path, image decision, and the
first-run verdict.

---

*See `templates/runner/README.md` for first-provision (no existing fleet),
and `.gitignore` for the private-repo pointer.*