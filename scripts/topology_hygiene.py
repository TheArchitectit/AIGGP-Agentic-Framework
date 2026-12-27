#!/usr/bin/env python3
# // spec: topology-deny-01, topology-scan-01, topology-fail-closed-01, topology-redact-01, topology-allow-01, topology-suite-01
"""topology_hygiene.py -- keep infrastructure names out of committed content.

A secret scanner does not know that a runner name, a host label, an overlay
network address or an internal DNS name is sensitive. This gate does: each
organization writes its own deny-list, and the gate fails on any committed
line, path or commit/tag message that matches it.

  topology_hygiene.py --tree                  tracked files in the checkout
  topology_hygiene.py --staged                staged additions (pre-commit)
  topology_hygiene.py --message-file FILE     one commit message (commit-msg)
  topology_hygiene.py --range BASE..HEAD      lines and messages a push adds
  topology_hygiene.py --all                   every commit and tag (pre-publish)
  topology_hygiene.py --check-config          validate the deny-list only
  topology_hygiene.py --self-test             dirty fixture fails, clean passes

  [--repo DIR] [--denylist FILE] [--allowlist FILE] [--external-only] [--suite]

--suite is how the uniform gate suite runs it: with no deny-list configured at
all, the verdict is NOT_RUN (exit 3) with a named blocker. A list that is named
but missing, or invalid, still exits 2.

Deny-list: --denylist, else $TOPOLOGY_DENYLIST, else
<repo>/.guardrails/topology-denylist.json. A PUBLIC repository must keep its
list OUTSIDE the tree (the list is itself the map); --external-only, or
TOPOLOGY_EXTERNAL_ONLY=1, refuses an in-tree list.

Exit: 0 clean; 1 findings; 2 unusable configuration or repository; 3 nothing
scanned. Only 0 is a pass. Matched values are never printed. Stdlib only.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

EXIT_OK, EXIT_FINDINGS, EXIT_CONFIG, EXIT_NOTHING = 0, 1, 2, 3
DEFAULT_DENYLIST = Path(".guardrails") / "topology-denylist.json"
DEFAULT_ALLOWLIST = Path(".guardrails") / "topology-allowlist.json"
TYPES = ("literal", "regex", "cidr", "dns_suffix")
RULE_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
IPV4 = re.compile(r"(?<![0-9.])(?:\d{1,3}\.){3}\d{1,3}(?![0-9]|\.[0-9])")
IPV6 = re.compile(r"(?<![0-9A-Za-z:.])[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?![0-9A-Za-z:])")
MESSAGE = "<commit-or-tag-message>"
# The NOT_RUN monitor requires a skip to name its blocker and an owner.
BLOCKER = ("no topology deny-list configured (set TOPOLOGY_DENYLIST; "
           "docs/TOPOLOGY-HYGIENE.md) owner:@repository-maintainer")


class ConfigError(Exception):
    """The gate cannot be trusted to have evaluated anything."""


class NotConfigured(Exception):
    """Suite run in a repository that has not been given a deny-list."""


class Rule:
    def __init__(self, rule_id: str, kind: str):
        self.id = rule_id
        self.kind = kind
        self.patterns: list[re.Pattern] = []
        self.networks: list = []

    def spans(self, line: str) -> list[tuple[int, int]]:
        out = [m.span() for p in self.patterns for m in p.finditer(line)]
        if self.networks:
            for finder in (IPV4, IPV6):
                for m in finder.finditer(line):
                    if self._in_network(m.group(0), line[m.end():]):
                        out.append(m.span())
        return out

    def _in_network(self, text: str, rest: str) -> bool:
        try:
            addr = ipaddress.ip_address(text)
        except ValueError:
            return False
        prefix = re.match(r"/(\d{1,3})", rest)
        for net in self.networks:
            if addr.version != net.version or addr not in net:
                continue
            # Writing the range itself (10.0.0.0/8) names no machine.
            if prefix and addr == net.network_address and int(prefix.group(1)) == net.prefixlen:
                continue
            return True
        return False


def _compile(rule: Rule, value: str) -> None:
    where = f"rule {rule.id}"
    if rule.kind == "cidr":
        try:
            rule.networks.append(ipaddress.ip_network(value))
        except ValueError:
            raise ConfigError(f"{where}: not a valid CIDR (host bits set, or a typo)") from None
        return
    if rule.kind == "literal":
        if len(value) < 3:
            raise ConfigError(f"{where}: a literal needs at least 3 characters")
        source = r"(?<![A-Za-z0-9])" + re.escape(value) + r"(?![A-Za-z0-9])"
    elif rule.kind == "dns_suffix":
        bare = value.strip(".")
        if not bare or len(bare) < 3:
            raise ConfigError(f"{where}: a DNS suffix needs at least 3 characters")
        source = (r"(?<![A-Za-z0-9-])(?:[A-Za-z0-9_-]+\.)+" + re.escape(bare)
                  + r"(?![A-Za-z0-9-]|\.[A-Za-z0-9])")
        if "." in bare:  # the bare domain is a disclosure too
            source += (r"|(?<![A-Za-z0-9.-])" + re.escape(bare)
                       + r"(?![A-Za-z0-9-]|\.[A-Za-z0-9])")
    else:
        source = value
    try:
        pattern = re.compile(source, re.IGNORECASE)
    except re.error as exc:
        raise ConfigError(f"{where}: regex does not compile: {exc.msg}") from None
    if pattern.search(""):
        raise ConfigError(f"{where}: pattern matches the empty string")
    rule.patterns.append(pattern)


def parse_denylist(doc: object) -> list[Rule]:
    if not isinstance(doc, dict) or doc.get("version") != 1:
        raise ConfigError("deny-list must be an object with \"version\": 1")
    entries = doc.get("rules")
    if not isinstance(entries, list) or not entries:
        raise ConfigError("deny-list has no rules -- an empty list protects nothing")
    rules, seen = [], set()
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ConfigError(f"rule #{i} is not an object")
        unknown = set(entry) - {"id", "type", "values", "examples"}
        if unknown:
            raise ConfigError(f"rule #{i} has unknown key(s): {', '.join(sorted(unknown))}")
        rule_id, kind, values = entry.get("id"), entry.get("type"), entry.get("values")
        if not isinstance(rule_id, str) or not RULE_ID.match(rule_id) or rule_id in seen:
            raise ConfigError(f"rule #{i}: id must be unique lower-case letters, digits, hyphens")
        seen.add(rule_id)
        if kind not in TYPES:
            raise ConfigError(f"rule {rule_id}: type must be one of {', '.join(TYPES)}")
        if not isinstance(values, list) or not values or not all(
                isinstance(v, str) and v.strip() == v and v for v in values):
            raise ConfigError(f"rule {rule_id}: values must be non-empty trimmed strings")
        rule = Rule(rule_id, kind)
        for value in values:
            _compile(rule, value)
        examples = entry.get("examples", [])
        if not isinstance(examples, list) or not all(isinstance(e, str) for e in examples):
            raise ConfigError(f"rule {rule_id}: examples must be strings")
        # A pattern that compiles can still never match. Regex rules must
        # prove they fire: every pattern hits an example, every example is hit.
        if kind == "regex":
            if not examples:
                raise ConfigError(f"rule {rule_id}: regex rules need examples")
            if any(not any(p.search(e) for e in examples) for p in rule.patterns):
                raise ConfigError(f"rule {rule_id}: a pattern matches none of the examples")
        if any(not rule.spans(e) for e in examples):
            raise ConfigError(f"rule {rule_id}: an example is not matched by the rule")
        rules.append(rule)
    return rules


def _read_json(path: Path, label: str) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{label} is unreadable or not JSON ({type(exc).__name__})") from None


def load_allowlist(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    doc = _read_json(path, "allowlist")
    entries = doc.get("entries") if isinstance(doc, dict) else None
    if not isinstance(entries, list):
        raise ConfigError("allowlist must be an object with an 'entries' list")
    for i, e in enumerate(entries):
        if not isinstance(e, dict) or not all(
                isinstance(e.get(k), str) and e[k].strip() for k in ("rule", "path", "reason")):
            raise ConfigError(f"allowlist entry {i} needs rule, path and reason")
    return entries


class Scan:
    def __init__(self, rules: list[Rule], allow: list[dict], skip: set[str]):
        self.rules, self.allow, self.skip = rules, allow, skip
        self.findings: set[tuple[str, str, int, str]] = set()
        self.used: set[int] = set()
        self.inputs = 0

    def redact(self, text: str) -> str:
        spans = sorted(s for r in self.rules for s in r.spans(text))
        out, last = [], 0
        for start, end in spans:
            if start >= last:
                out.append(text[last:start] + "[redacted]")
                last = end
            else:
                last = max(last, end)
        return "".join(out) + text[last:]

    def line(self, path: str, number: int, text: str, where: str) -> None:
        if path in self.skip:
            return
        for rule in self.rules:
            if not rule.spans(text):
                continue
            allowed = [i for i, e in enumerate(self.allow)
                       if e["rule"] == rule.id and e["path"] == path]
            if allowed:
                self.used.update(allowed)
            else:
                self.findings.add((rule.id, path, number, where))

    def content(self, path: str, data: bytes, where: str) -> None:
        self.inputs += 1
        self.line(path, 0, path, where)  # a file name can disclose a host
        # NUL bytes removed so UTF-16 text is still read; binaries are scanned too.
        text = data.replace(b"\x00", b"").decode("utf-8", "replace")
        for number, line in enumerate(text.split("\n"), 1):
            self.line(path, number, line, where)

    def message(self, text: str, where: str) -> None:
        self.inputs += 1
        for number, line in enumerate(text.split("\n"), 1):
            self.line(MESSAGE, number, line, where)


def git(repo: Path, *args: str, stdin: bytes | None = None) -> bytes:
    cmd = ["git", "-C", str(repo), "-c", "core.quotepath=false", *args]
    try:
        run = subprocess.run(cmd, input=stdin, capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ConfigError(f"git could not run ({type(exc).__name__})") from None
    if run.returncode != 0:
        raise ConfigError(f"git {args[0]} failed (exit {run.returncode})")
    return run.stdout


def _s(raw: bytes) -> str:
    return raw.decode("utf-8", "surrogateescape")


def scan_tree(scan: Scan, repo: Path) -> None:
    for raw in git(repo, "ls-files", "-z", "--stage").split(b"\0"):
        if not raw:
            continue
        meta, name = raw.split(b"\t", 1)
        mode, path = meta.split()[0], _s(name)
        target = repo / path
        if mode == b"160000":  # submodule pointer: its repo runs its own gate
            continue
        if target.is_symlink():
            scan.content(path, os.readlink(target).encode("utf-8", "surrogateescape"), "tree")
        elif target.is_file():
            scan.content(path, target.read_bytes(), "tree")


def scan_patch(scan: Scan, patch: bytes, where: str) -> None:
    """Added lines of a -U0 patch, tracked by hunk counts (not by prefixes)."""
    path, number, old_left, new_left = "", 0, 0, 0
    for raw in patch.split(b"\n"):
        if old_left or new_left:
            if raw.startswith(b"+"):
                scan.line(path, number, raw[1:].replace(b"\x00", b"").decode("utf-8", "replace"), where)
                number += 1
                new_left -= 1
            elif raw.startswith(b"-"):
                old_left -= 1
            continue
        hunk = re.match(rb"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", raw)
        if hunk:
            old_left = int(hunk.group(1) or 1)
            number = int(hunk.group(2))
            new_left = int(hunk.group(3) or 1)
        elif raw.startswith(b"+++ "):
            path = _s(raw[4:]).rstrip("\t")
            path = path[2:] if path.startswith("b/") else path


PATCH_FLAGS = ("-U0", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
               "--text", "--src-prefix=a/", "--dst-prefix=b/")


def _scan_names(scan: Scan, names: bytes, where: str) -> None:
    for name in names.split(b"\0"):
        if name.strip():
            scan.inputs += 1
            path = _s(name.lstrip(b"\n"))
            scan.line(path, 0, path, where)


def scan_staged(scan: Scan, repo: Path) -> None:
    _scan_names(scan, git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z",
                          "--diff-filter=d"), "staged")
    # A deletion-only commit is a real input with nothing added.
    scan.inputs += len(git(repo, "diff", "--cached", "--name-only", "--diff-filter=D").split())
    scan_patch(scan, git(repo, "diff", "--cached", *PATCH_FLAGS), "staged")


def _full_history_required(repo: Path) -> None:
    if git(repo, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ConfigError("shallow clone: history scopes need the full history (fetch-depth: 0)")


def _commit_messages(scan: Scan, repo: Path, *revs: str) -> list[str]:
    commits = []
    for record in git(repo, "log", "--format=%H%x00%B%x00%x01", *revs).split(b"\x01"):
        parts = record.lstrip(b"\n").split(b"\0")
        if len(parts) >= 2:
            sha = _s(parts[0])
            commits.append(sha)
            scan.message(parts[1].decode("utf-8", "replace"), f"commit {sha[:12]}")
    return commits


def scan_range(scan: Scan, repo: Path, spec: str) -> None:
    if ".." not in spec:
        raise ConfigError("--range needs BASE..HEAD")
    base, head = spec.split("..", 1)
    _full_history_required(repo)
    for rev in (base, head):
        if rev.startswith("-") or not rev:
            raise ConfigError("--range needs BASE..HEAD")
        git(repo, "rev-parse", "--verify", "--quiet", rev + "^{object}")
    # Commit by commit: a name added and removed inside one push is still
    # published by that push.
    for sha in _commit_messages(scan, repo, f"{base}..{head}"):
        where = f"commit {sha[:12]}"
        show = ("diff-tree", "-r", "-m", "--root", "--no-commit-id")
        _scan_names(scan, git(repo, *show, "--name-only", "--no-renames", "--diff-filter=d",
                              "-z", sha), where)
        scan_patch(scan, git(repo, *show, "-p", *PATCH_FLAGS, sha), where)


def scan_all(scan: Scan, repo: Path) -> None:
    _full_history_required(repo)
    commits = _commit_messages(scan, repo, "--all")
    if not commits:
        return
    pairs: dict[tuple[str, str], str] = {}
    listing = git(repo, "log", "--all", "--format=%x01%H", "--raw", "--no-abbrev",
                  "--no-renames", "--root", "-m", "-z")
    sha, meta = "", None
    for token in listing.split(b"\0"):
        token = token.lstrip(b"\n")
        if token.startswith(b"\x01"):
            head, _, token = token[1:].partition(b"\n")
            sha = _s(head.split(b" ")[0])[:12]
            token = token.lstrip(b"\n")
        if token.startswith(b":"):
            meta = token.split()
        elif token and meta:
            mode, blob = meta[1], _s(meta[3])
            if mode != b"160000" and blob.strip("0"):
                pairs.setdefault((blob, _s(token)), sha)
            meta = None
    wanted = sorted({blob for blob, _ in pairs})
    batch = git(repo, "cat-file", "--batch", stdin=("\n".join(wanted) + "\n").encode())
    blobs, offset = {}, 0
    for blob in wanted:
        end = batch.index(b"\n", offset)
        header = batch[offset:end].split()
        if len(header) != 3:
            raise ConfigError("a reachable blob is missing: partial clone or damaged repository")
        size = int(header[2])
        blobs[blob] = batch[end + 1:end + 1 + size]
        offset = end + 2 + size
    for (blob, path), commit in pairs.items():
        scan.content(path, blobs[blob], f"commit {commit}")
    tags = git(repo, "for-each-ref", "refs/tags", "--format=%(objecttype)%00%(contents)%00%01")
    for record in tags.split(b"\x01"):
        parts = record.lstrip(b"\n").split(b"\0")
        if parts[0] == b"tag":
            scan.message(parts[1].decode("utf-8", "replace"), "annotated tag")
    refs = git(repo, "for-each-ref", "--format=%(refname)").split(b"\n")
    for ref in filter(None, refs):
        scan.line("<ref-name>", 0, _s(ref), "ref")


def self_test() -> int:
    """Negative control with placeholder names: the gate must be able to fail."""
    doc = {"version": 1, "rules": [
        {"id": "runner", "type": "literal", "values": ["runner-01"]},
        {"id": "private-net", "type": "cidr", "values": ["192.0.2.0/24"]},
        {"id": "internal-dns", "type": "dns_suffix", "values": ["example.internal"]},
        {"id": "node", "type": "regex", "values": [r"build-node-\d+"], "examples": ["build-node-7"]},
    ]}
    dirty = ["runs-on: runner-01", "addr 192.0.2.10", "db.example.internal", "on build-node-4"]
    clean = ["runs-on: self-hosted", "addr 203.0.113.10", "db.example.com", "on a build node"]
    with tempfile.TemporaryDirectory() as tmp:
        denylist = Path(tmp) / "list.json"
        denylist.write_text(json.dumps(doc), encoding="utf-8")
        results = []
        for name, lines in (("dirty", dirty), ("clean", clean)):
            repo = Path(tmp) / name
            repo.mkdir()
            git(repo, "init", "-q")
            (repo / "notes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            git(repo, "add", "notes.txt")
            scan = Scan(parse_denylist(doc), [], set())
            scan_tree(scan, repo)
            results.append(len(scan.findings))
    ok = results == [4, 0]
    print(f"[topology] self-test {'OK' if ok else 'FAIL'}: dirty fixture {results[0]}/4 "
          f"findings, clean fixture {results[1]} findings")
    return EXIT_OK if ok else EXIT_FINDINGS


def run(args: argparse.Namespace) -> int:
    if args.self_test:
        return self_test()
    repo = Path(args.repo).resolve()
    if git(repo, "rev-parse", "--is-bare-repository").strip() == b"true":
        if not (args.all or args.range or args.check_config):
            raise ConfigError("a bare repository has only history: use --all or --range")
        top = repo
    else:
        top = Path(_s(git(repo, "rev-parse", "--show-toplevel")).strip()).resolve()
    chosen = args.denylist or os.environ.get("TOPOLOGY_DENYLIST") or ""
    path = Path(chosen).resolve() if chosen else top / DEFAULT_DENYLIST
    if not path.is_file():
        # lexists: a dangling in-tree list is a broken list, not an absent one.
        if args.suite and not chosen and not os.path.lexists(path):
            raise NotConfigured
        raise ConfigError("no deny-list found (--denylist, TOPOLOGY_DENYLIST, or "
                          f"{DEFAULT_DENYLIST}); an unconfigured gate is not a pass")
    inside = path.resolve().is_relative_to(top) if hasattr(Path, "is_relative_to") \
        else str(path.resolve()).startswith(str(top) + os.sep)
    external = args.external_only or os.environ.get("TOPOLOGY_EXTERNAL_ONLY") == "1"
    if inside and external:
        raise ConfigError("external-only: the deny-list must live outside this repository")
    rules = parse_denylist(_read_json(path, "deny-list"))
    if args.check_config:
        print(f"[topology] deny-list OK: {len(rules)} rule(s)")
        return EXIT_OK
    allow = load_allowlist(Path(args.allowlist) if args.allowlist else top / DEFAULT_ALLOWLIST)
    skip = {path.resolve().relative_to(top).as_posix()} if inside else set()
    scan = Scan(rules, allow, skip)
    if args.tree:
        scope = "tree"
        scan_tree(scan, top)
    elif args.staged:
        scope = "staged"
        scan_staged(scan, top)
    elif args.message_file:
        scope = "commit message"
        text = Path(args.message_file).read_text(encoding="utf-8", errors="replace")
        scan.message("\n".join(l for l in text.split("\n") if not l.startswith("#")), "new commit")
    elif args.range:
        scope = "range"
        scan_range(scan, top, args.range)
    else:
        scope = "all history"
        scan_all(scan, top)
    print(f"[topology] scope: {scope}; {scan.inputs} input(s); {len(rules)} rule(s)")
    if not scan.inputs:
        print("[topology] NOT_RUN: nothing was scanned", file=sys.stderr)
        return EXIT_NOTHING
    for rule_id, file, number, where in sorted(scan.findings):
        at = f"{scan.redact(file)}:{number}" if number else f"{scan.redact(file)} (name)"
        print(f"[topology] FINDING rule={rule_id} {at} [{where}]")
    if args.tree or args.all:
        for i, e in enumerate(allow):
            if i not in scan.used:
                print(f"[topology] note: stale allowlist entry {i} (rule={e['rule']})")
    if scan.findings:
        print(f"[topology] FAIL: {len(scan.findings)} finding(s); values are withheld")
        return EXIT_FINDINGS
    print("[topology] OK: no deny-list matches")
    return EXIT_OK


def main(argv: list[str] | None = None,
         status: dict | None = None) -> int:
    ap = argparse.ArgumentParser(prog="topology_hygiene")
    scope = ap.add_mutually_exclusive_group(required=True)
    for flag in ("--tree", "--staged", "--all", "--check-config", "--self-test"):
        scope.add_argument(flag, action="store_true")
    scope.add_argument("--range")
    scope.add_argument("--message-file")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--denylist")
    ap.add_argument("--allowlist")
    ap.add_argument("--external-only", action="store_true")
    ap.add_argument("--suite", action="store_true",
                    help="suite run: no deny-list configured is NOT_RUN, not an error")
    args = ap.parse_args(argv)
    try:
        return run(args)
    except NotConfigured:
        if status is not None:
            status["blocker"] = BLOCKER
        print(f"[topology] NOT_RUN: {BLOCKER}", file=sys.stderr)
        return EXIT_NOTHING
    except ConfigError as exc:
        print(f"[topology] UNUSABLE: {exc}", file=sys.stderr)
        return EXIT_CONFIG


if __name__ == "__main__":
    status: dict = {}
    code = main(status=status)
    try:
        import gate_report
    except ImportError:  # copied alone into a consumer: the verdict stands
        sys.exit(code)
    if "--check-config" in sys.argv or "--message-file" in sys.argv:
        sys.exit(code)
    if status.get("blocker"):
        sys.exit(gate_report.report(
            "topology-hygiene", "NOT_RUN", 0, "no deny-list configured",
            standard=gate_report.standard_digest(Path.cwd(), [__file__]),
            details=status["blocker"]))
    sys.exit(gate_report.finish("topology-hygiene", code, standard=[__file__]))
