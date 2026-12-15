"""Exercise the production history matcher on both generated ledger families."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_secret_scan_history import historical_finding, run_history, windows_bash  # noqa: F401


@pytest.mark.parametrize("family,expected", [("aggregate", 182), ("batches", 1)])
@pytest.mark.parametrize("case", ["source", "archive", "path", "revision", "tree", "line"])
def test_ledger_history_is_bound_to_one_source_location(tmp_path, family, expected, case):
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / ".guardrails/secret-allowlist.json").read_text(encoding="utf-8"))
    prefix = f"openspec/changes/dg-02-evidence-ledger-reconciliation/{family}/"
    rows = [entry for entry in config["entries"]
            if entry.get("source_path", "").startswith(prefix) and entry["rule"] == "generic-api-key"]
    # Other ledger dispositions outside the generated aggregate evidence are unrelated.
    if family == "aggregate":
        rows = [entry for entry in rows if entry["source_path"].startswith(prefix + "evidence/")]
    assert len(rows) == expected
    assert all(entry.get("scope") == "history" and len(entry["lines"]) == 1 for entry in rows)
    entry = rows[0]
    path = entry["source_path"]
    line = entry["lines"][0]
    archived = path.replace("openspec/changes/", "openspec/changes/archive/2026-12-10-", 1)
    finding = historical_finding(File=path, RuleID="generic-api-key",
                                 Commit=entry["commit_sha"], StartLine=line)
    finding.update({
        "source": {},
        "archive": {"File": archived},
        "path": {"File": path + ".other"},
        "revision": {"Commit": "b" * 40},
        "tree": {"Commit": ""},
        "line": {"StartLine": line + 1},
    }[case])
    # Do not conflate an archived tree's own legacy permission with the new entry.
    _, result = run_history(tmp_path, [entry], finding,
                            scope="--tree" if case == "tree" else "--all")
    assert result.returncode == (0 if case == "source" else 1)
    expected_verdict = "allowlisted" if case == "source" else "FINDING"
    assert f"[secret-scan] {expected_verdict}:" in result.stdout
