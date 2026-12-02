#!/usr/bin/env python3
"""Read the selected GitHub App installation's repository reach.

The token is process-only and never enters the snapshot or error document.
# spec: sweep-01, sweep-03, ci-06
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from hub.github_client import GitHubClient  # noqa: E402
from hub.sweep import atomic_write_json  # noqa: E402


class ReachUnavailable(Exception):
    def __init__(self, document):
        super().__init__(document["error"])
        self.document = document


def snapshot(client: GitHubClient, *, token_mode: str, tier: str,
             max_retries: int = 3, declared: list[str] | None = None) -> dict:
    if token_mode != "app" or tier != "T1":
        raise ReachUnavailable({"error": "selected credential is not an owner-scoped App installation",
                                "state": "reach_unknown", "limit_class": "UNKNOWN"})
    repositories, rate_limits = [], []
    expected_total = None
    for page in range(1, 1001):
        result = client.request_with_backoff(
            f"/installation/repositories?per_page=100&page={page}",
            max_retries=max_retries)
        rate_limits.extend(result.rate_limits)
        if result.exhausted:
            info = result.rate_limit.as_dict() if result.rate_limit else None
            raise ReachUnavailable({
                "error": "installation reach is unavailable after bounded retries",
                "state": "rate_limited", "limit_class": info["classification"] if info else "UNKNOWN",
                "not_before": result.not_before, "rate_limits": result.rate_limits,
                "identity_readbacks": [],
            })
        if result.status != 200 or not isinstance(result.body, dict):
            raise ReachUnavailable({"error": "installation reach could not be established",
                                    "state": "reach_unknown", "http_status": result.status,
                                    "limit_class": "UNKNOWN", "rate_limits": result.rate_limits})
        page_repos = result.body.get("repositories")
        if not isinstance(page_repos, list):
            raise ReachUnavailable({"error": "installation reach response had no repositories list",
                                    "state": "reach_unknown", "limit_class": "UNKNOWN",
                                    "rate_limits": result.rate_limits})
        total = result.body.get("total_count")
        if total is not None and (isinstance(total, bool) or not isinstance(total, int) or total < 0):
            raise ReachUnavailable({"error": "installation reach response had malformed total_count",
                                    "state": "reach_unknown", "limit_class": "UNKNOWN"})
        if expected_total is None:
            expected_total = total
        elif total != expected_total:
            raise ReachUnavailable({"error": "installation reach total_count changed during pagination",
                                    "state": "reach_unknown", "limit_class": "UNKNOWN"})
        repositories.extend(page_repos)
        if expected_total is not None and len(repositories) >= expected_total:
            break
        if expected_total is None and len(page_repos) < 100:
            raise ReachUnavailable({"error": "installation reach omitted authoritative total_count",
                                    "state": "reach_unknown", "limit_class": "UNKNOWN"})
        if len(page_repos) < 100:
            raise ReachUnavailable({"error": "installation reach pagination ended before total_count",
                                    "state": "reach_unknown", "limit_class": "UNKNOWN"})
    else:
        raise ReachUnavailable({"error": "installation reach pagination did not terminate",
                                "state": "reach_unknown", "limit_class": "UNKNOWN"})
    names = []
    for repository in repositories:
        if not isinstance(repository, dict) or not isinstance(repository.get("full_name"), str):
            raise ReachUnavailable({"error": "installation reach had a malformed repository",
                                    "state": "reach_unknown", "limit_class": "UNKNOWN"})
        names.append(repository["full_name"])
    if len({name.casefold() for name in names}) != len(names):
        raise ReachUnavailable({"error": "installation reach repository count contained duplicates",
                                "state": "reach_unknown", "limit_class": "UNKNOWN"})
    names = sorted(names, key=str.casefold)
    if expected_total is not None and len(names) != expected_total:
        raise ReachUnavailable({"error": "installation reach repository count did not match total_count",
                                "state": "reach_unknown", "limit_class": "UNKNOWN"})
    # The snapshot is evidence for this sweep, not a second declaration.  Keep
    # only the intersection with the declared GitHub targets; never add an
    # installation-visible repository to the sweep's scope.
    if declared is not None:
        declared_names = {_github_name(value) for value in declared}
        declared_names.discard(None)
        names = [name for name in names if name.casefold() in declared_names]
    identity = f"{token_mode}:{tier}:{hashlib.sha256(chr(10).join(names).encode()).hexdigest()}"
    return {"schema_version": 1, "token_mode": token_mode, "tier": tier,
            "reach_identity": identity, "repositories": names,
            "repository_count": len(names),
            "rate_limit_classifications": sorted({e["classification"] for e in rate_limits})}


def _github_name(value: str) -> str | None:
    parsed = urlparse(value)
    if parsed.scheme != "https" or parsed.netloc.casefold() != "github.com":
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 2:
        return None
    return f"{parts[0]}/{parts[1].removesuffix('.git')}".casefold()


def _read_declared(path: str) -> list[str]:
    values = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            values.append(line)
    if not values:
        raise ValueError("declaration is empty")
    if len(set(values)) != len(values):
        raise ValueError("declaration contains duplicate URLs")
    return values


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--error", required=True)
    parser.add_argument("--declared", required=True,
                        help="the declaration this snapshot is allowed to intersect")
    parser.add_argument("--max-retries", type=int, default=3)
    args = parser.parse_args(argv)
    def remove(path: str) -> None:
        Path(path).unlink(missing_ok=True)

    token = os.environ.get("GH_TOKEN", "")
    if not token:
        remove(args.out)
        atomic_write_json(args.error, {"error": "GH_TOKEN is absent; installation reach was not attempted",
                                       "state": "reach_unknown", "limit_class": "UNKNOWN"})
        return 3
    mode = os.environ.get("TOKEN_MODE", "unknown")
    tier = os.environ.get("TOKEN_TIER", "T1" if mode == "app" else "T2" if mode == "workflow" else "UNKNOWN")
    try:
        declared = _read_declared(args.declared) if args.declared else None
    except (OSError, ValueError):
        document = {"error": "declaration could not be read or validated",
                    "state": "reach_unknown", "limit_class": "UNKNOWN"}
        atomic_write_json(args.error, document)
        remove(args.out)
        return 3
    client = GitHubClient(api_base=os.environ.get("GITHUB_API_URL", "https://api.github.com"), token=token)
    try:
        document = snapshot(client, token_mode=mode, tier=tier, max_retries=args.max_retries,
                            declared=declared)
    except ReachUnavailable as exc:
        atomic_write_json(args.error, exc.document)
        remove(args.out)
        print(f"[installation-reach] {exc.document['error']}; class={exc.document.get('limit_class', 'UNKNOWN')}", file=sys.stderr)
        return 4
    except Exception as exc:  # transport, JSON, and unexpected API failures are unknown reach
        document = {"error": f"installation reach could not be established: {exc}",
                    "state": "reach_unknown", "limit_class": "UNKNOWN"}
        atomic_write_json(args.error, document)
        remove(args.out)
        print(f"[installation-reach] {document['error']}", file=sys.stderr)
        return 4
    atomic_write_json(args.out, document)
    remove(args.error)
    print(f"[installation-reach] reached={document['repository_count']} token_mode={mode} tier={tier}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
