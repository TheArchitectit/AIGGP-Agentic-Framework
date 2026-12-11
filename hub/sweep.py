# // spec: coh-consumer-evidence-05
"""Durable, credential-free monitor sweep state.

The sweep is deliberately a small policy layer around the transport client.
It never persists headers, response bodies, tokens, or raw exception text.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
import time
from pathlib import Path
from typing import Callable

SUCCESS_STATES = frozenset({"clean", "findings", "scanned"})
SCHEMA_VERSION = 1
_FORBIDDEN = {"authorization", "token", "credential", "secret", "password",
              "private_key", "body", "headers", "response"}


class CheckpointError(ValueError):
    pass


class RateLimited(Exception):
    """Scanner signal carrying a transport result, without serializing it."""

    def __init__(self, result):
        super().__init__("rate-limit retry window exhausted")
        self.result = result


def _digest(value) -> str:
    encoded = json.dumps(value, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def _assert_safe(node, path="$", *, checkpoint=True) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if str(key).casefold() in _FORBIDDEN:
                raise CheckpointError(f"refusing unsafe field at {path}.{key}")
            _assert_safe(value, f"{path}.{key}", checkpoint=checkpoint)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _assert_safe(value, f"{path}[{index}]", checkpoint=checkpoint)


def atomic_write_json(path: str | Path, document: dict) -> None:
    """Replace a JSON document atomically and with mode 0600."""
    _assert_safe(document)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=destination.parent,
                                     prefix=f".{destination.name}.", suffix=".tmp")
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
        destination.chmod(0o600)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _result_projection(result) -> dict:
    """Keep only transport metadata explicitly safe for a checkpoint."""
    def attr(name, default=None):
        value = getattr(result, name, default)
        return value if isinstance(value, (str, int, float, bool, type(None))) else default

    out = {"state": "rate_limited", "transport_attempts": attr("attempts", 0),
           "not_before": attr("not_before"), "limit_class": "UNKNOWN"}
    info = getattr(result, "rate_limit", None)
    classification = getattr(info, "classification", None)
    if classification in {"PRIMARY", "SECONDARY", "UNKNOWN"}:
        out["limit_class"] = classification
    history = getattr(result, "rate_limits", [])
    if isinstance(history, list):
        out["rate_limits"] = [
            {k: item.get(k) for k in ("classification", "status", "remaining",
                                       "reset", "retry_after", "evidence")}
            for item in history if isinstance(item, dict)
        ]
    return out


def summarize(declared, reached, records, *, reach_identity, declaration_change=None):
    reachable = set(reached)
    repos = []
    states = {}
    for name in declared:
        record = dict(records.get(name) or {"state": "pending"})
        record["name"] = name
        if name not in reachable:
            record = {"name": name, "state": "unreachable_by_construction"}
        repos.append(record)
        state = record["state"]
        states[state] = states.get(state, 0) + 1
    scanned = sum(1 for name in declared if name in reachable and
                  records.get(name, {}).get("state") in SUCCESS_STATES)
    unfinished = [r["name"] for r in repos if r["name"] in reachable and
                   r.get("state") not in SUCCESS_STATES]
    unreachable = [r["name"] for r in repos if r["name"] not in reachable]
    measured_reach = len(set(declared).intersection(reachable))
    report = {"schema_version": SCHEMA_VERSION, "declared": len(declared),
              "reached": measured_reach, "scanned": scanned,
              "coverage_complete": bool(declared) and bool(measured_reach) and not unfinished,
              "states": states, "repos": repos, "unfinished": unfinished,
              "unreachable": unreachable, "next_cursor": next((i for i, name in enumerate(declared)
                  if name in reachable and name in unfinished), None),
              "reach_identity": reach_identity}
    if declaration_change:
        report["declaration_change"] = declaration_change
    return report


def sweep_exit_code(report: dict) -> int:
    if not report.get("coverage_complete", False):
        return 4
    return 1 if any(r.get("state") == "findings" for r in report.get("repos", [])) else 0


class ResumableSweep:
    def __init__(self, checkpoint_path, report_path=None, *, clock=time.time):
        self.checkpoint_path = Path(checkpoint_path)
        self.report_path = Path(report_path) if report_path else None
        self._clock = clock

    def _load(self):
        if not self.checkpoint_path.is_file():
            return {}
        try:
            data = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CheckpointError("checkpoint is unreadable") from exc
        if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
            raise CheckpointError("checkpoint schema is not supported")
        _assert_safe(data)
        if "overall_not_before" in data and data["overall_not_before"] is not None \
                and (isinstance(data["overall_not_before"], bool)
                     or not isinstance(data["overall_not_before"], (int, float))
                     or not math.isfinite(data["overall_not_before"])):
            raise CheckpointError("checkpoint contains a non-numeric global deadline")
        repos = data.get("repos", {})
        if not isinstance(repos, dict):
            raise CheckpointError("checkpoint repository states are malformed")
        valid = SUCCESS_STATES | {"pending", "failed", "rate_limited", "unreachable_by_construction"}
        for name, record in repos.items():
            if not isinstance(name, str) or not isinstance(record, dict):
                raise CheckpointError("checkpoint repository record is malformed")
            if record.get("state") not in valid:
                raise CheckpointError("checkpoint contains an unknown repository state")
            for key in ("not_before",):
                if key in record and record[key] is not None and (
                        isinstance(record[key], bool) or not isinstance(record[key], (int, float))
                        or not math.isfinite(record[key])):
                    raise CheckpointError("checkpoint contains a non-numeric deadline")
        return data

    def run(self, declared: list[str], reached: list[str], scanner: Callable[[str], dict], *, reach_identity: str):
        if len(set(declared)) != len(declared):
            raise CheckpointError("declaration contains duplicate identities")
        previous = self._load()
        declaration_digest, reach_digest = _digest(declared), _digest(sorted(set(reached)))
        inputs_equal = (previous.get("declaration_digest") == declaration_digest and
                previous.get("reach_digest") == reach_digest and
                previous.get("reach_identity") == reach_identity)
        same = inputs_equal and not previous.get("coverage_complete", False)
        old = previous.get("repos", {}) if same else {}
        if not isinstance(old, dict):
            raise CheckpointError("checkpoint repository states are malformed")
        records = {name: dict(old.get(name) or {"state": "pending", "attempts": 0})
                   for name in declared}
        change = None
        if previous and not inputs_equal:
            change = {"added": sorted(set(declared) - set(previous.get("declaration", []))),
                      "removed": sorted(set(previous.get("declaration", [])) - set(declared)),
                      "previous_digest": previous.get("declaration_digest"),
                      "reason": "declaration or reach changed; previous results not reused"}
        data = {"schema_version": SCHEMA_VERSION, "declaration_digest": declaration_digest,
                "declaration": declared, "reach_digest": reach_digest,
                "reach_identity": reach_identity, "reach": sorted(set(reached)), "repos": records}
        prior_deadline = previous.get("overall_not_before")
        if isinstance(prior_deadline, (int, float)):
            data["overall_not_before"] = prior_deadline
        if change:
            data["declaration_change"] = change

        def persist():
            report = summarize(declared, reached, records, reach_identity=reach_identity,
                               declaration_change=change)
            data.update({k: report[k] for k in ("declared", "reached", "scanned", "coverage_complete",
                                                "states", "unfinished", "unreachable", "next_cursor")})
            data["repos"] = records
            atomic_write_json(self.checkpoint_path, data)
            if self.report_path:
                atomic_write_json(self.report_path, report)
            return report

        persist()
        overall = data.get("overall_not_before")
        if isinstance(overall, (int, float)) and overall > self._clock():
            return persist()
        reachable = set(reached)
        for index, name in enumerate(declared):
            if name not in reachable:
                records[name] = {"name": name, "state": "unreachable_by_construction"}
                persist()
                continue
            if records[name].get("state") in SUCCESS_STATES:
                continue
            not_before = records[name].get("not_before")
            if isinstance(not_before, (int, float)) and not_before > self._clock():
                # A daemon poll must never sleep until a persisted deadline;
                # leave the record pending for the next scheduled cycle.
                return persist()
            attempts = int(records[name].get("attempts", 0) or 0) + 1
            try:
                result = dict(scanner(name))
            except RateLimited as exc:
                record = _result_projection(exc.result)
                record.update({"name": name, "attempts": attempts})
                records[name] = record
                if isinstance(record.get("not_before"), (int, float)):
                    data["overall_not_before"] = max(
                        float(data.get("overall_not_before", 0) or 0),
                        float(record["not_before"]))
                persist()
                return summarize(declared, reached, records,
                                 reach_identity=reach_identity,
                                 declaration_change=change)
            except Exception as exc:  # noqa: BLE001 - do not persist raw errors
                records[name] = {"name": name, "state": "failed", "attempts": attempts,
                                 "reason": f"{type(exc).__name__}: scan did not complete"}
                persist()
            else:
                allowed = {"state", "rate_limits", "http_status"}
                safe = {k: v for k, v in result.items() if k in allowed}
                if safe.get("state") not in SUCCESS_STATES:
                    raise CheckpointError("scanner returned an unknown success state")
                safe["name"], safe["attempts"] = name, attempts
                safe.pop("not_before", None)
                records[name] = safe
                persist()
        return persist()
