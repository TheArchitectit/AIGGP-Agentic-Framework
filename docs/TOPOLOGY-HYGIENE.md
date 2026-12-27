# Topology hygiene gate

Requirement ids: `topology-deny-01`, `topology-scan-01`,
`topology-fail-closed-01`, `topology-redact-01`, `topology-allow-01`,
`topology-suite-01`.

A secret scanner catches credentials. It says nothing about a runner name, a
host label, an overlay network address or an internal DNS name, and those map
your environment just as well. `scripts/topology_hygiene.py` fails when
committed content matches a deny-list your organization writes.

## Write your deny-list

```json
{
  "version": 1,
  "rules": [
    {"id": "runner", "type": "literal", "values": ["runner-01", "runner-02"]},
    {"id": "host", "type": "regex", "values": ["build-node-[0-9]+"],
     "examples": ["build-node-7"]},
    {"id": "private-net", "type": "cidr", "values": ["10.0.0.0/8"]},
    {"id": "internal-dns", "type": "dns_suffix", "values": ["example.internal"]}
  ]
}
```

| Type | Matches |
|---|---|
| `literal` | The text, any case, not inside a longer letter or digit run. |
| `regex` | A Python regular expression, any case. `examples` are required. |
| `cidr` | Any IPv4 or IPv6 address inside the range. Writing the range itself (`10.0.0.0/8`) is not a finding. |
| `dns_suffix` | Any name under the suffix; a dotted suffix also matches on its own. |

Rules are checked when loaded. A regex that does not compile, matches the empty
string, or does not match its own examples stops the gate. So does an empty
list. Rule ids appear in CI logs, so keep them generic.

## Where the list lives

The list is itself a map of your network.

- **Public repository:** keep it outside the tree. Point `--denylist` or
  `TOPOLOGY_DENYLIST` at it, and set `TOPOLOGY_EXTERNAL_ONLY=1` so an in-tree
  list is refused. The CI templates take it from a CI secret.
- **Private repository:** you may commit `.guardrails/topology-denylist.json`.
  That one file is excluded from the scan. Remove it, and its history, before
  the repository is ever made public.

Keep the master copy in one private place and push it to each repository.

## Run it

```bash
python3 scripts/topology_hygiene.py --check-config       # list is valid
python3 scripts/topology_hygiene.py --tree               # tracked files
python3 scripts/topology_hygiene.py --staged             # before a commit
python3 scripts/topology_hygiene.py --range BASE..HEAD   # what a push adds
python3 scripts/topology_hygiene.py --all                # every commit and tag
python3 scripts/topology_hygiene.py --self-test          # the gate can fail
```

| Exit | Meaning |
|---|---|
| 0 | Clean. The only pass. |
| 1 | Findings. |
| 2 | Unusable: no list, bad list, shallow clone, not a repository. |
| 3 | Nothing was scanned. |

Output names the rule, path, line and commit. The matched value is never
printed.

## In the uniform gate suite

The gate is `topology-hygiene` in `.guardrails/openspec-gate-suite.json`, listed
after `secret-scan`. The suite runs:

```bash
python3 scripts/topology_hygiene.py --repo . --tree --suite
```

| Deny-list | Suite verdict |
|---|---|
| Configured, no match | OK |
| Configured, a match | FAIL (exit 1) |
| Named but missing, or invalid | exit 2, a failure |
| Not configured at all | NOT_RUN (exit 3) with a named blocker |

The suite step checks the current tree only. Keep the standalone job (pushed
commits and messages) and the local hooks. A consumer with a hand-written suite
runner has to add this gate to it.

## Roll it into a repository

1. Run `--all` first. It shows what is already in history.
2. Clean the current tree, or the gate is red from the first push. Deciding
   whether to rewrite history is a separate step, and it has to happen before a
   repository with old matches goes public.
3. Copy the script and `templates/github-workflows/topology-hygiene.yml` (or the
   GitLab twin) into the repository and set the deny-list.
4. Add the local hooks so a match is stopped before it is committed:

   ```yaml
   repos:
     - repo: https://github.com/TheArchitectit/AIGGP-Agentic-Framework
       rev: <commit>
       hooks:
         - id: topology-hygiene
         - id: topology-hygiene-message
   ```

   Install both stages: `pre-commit install -t pre-commit -t commit-msg`.

## What it cannot do

- CI runs after a push. Only the local hooks stop a match from leaving a
  machine, and a hook can be skipped.
- `--all` covers refs present in the clone. Hosted pull request refs, forks,
  CI logs, issue text and server caches are outside it.
- It matches what the list names. A new host needs a new entry.
- Compressed or encoded content is not decoded.

## Exceptions

`.guardrails/topology-allowlist.json` names a rule, an exact path and a reason.
All three are required. Unused entries are reported.

```json
{"entries": [{"rule": "private-net", "path": "docs/networking.md",
              "reason": "textbook example address"}]}
```
