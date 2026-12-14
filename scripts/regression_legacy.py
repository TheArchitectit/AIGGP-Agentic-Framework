#!/usr/bin/env python3
# // spec: base-open-01
"""regression_legacy.py — the legacy-seal channel of the regression gate.

Split out of regression_check.py to keep every shipped file under the 300/500
line contract. It owns the one run-scoped record of what the seal covered
(base-open-01) and the uniform gate report for the scan, so regression_check
keeps its own concern: which findings the diff produced.

`legacy_status.evaluate` decides what a sealed row is; this module only
reports. A legacy `open` row the run read and the seal does not name is
NOT_RUN for that channel — the pattern scan ran without it, and the report
must say so rather than let the missing row read as "nothing to enforce".
"""
from __future__ import annotations

import sys

#: The last run's seal resolution (``regression_check`` fills it).
LEGACY: dict = {}


def problems() -> list[str]:
    """Seal findings for this run: a stale/degenerate manifest is a defect."""
    return list(LEGACY.get("problems") or []) + list(LEGACY.get("stale", {}).values())


def scope_note() -> str:
    """One line naming the seal's coverage, for the gate report surfaces."""
    declared = len(LEGACY.get("rows") or {})
    sealed = len(LEGACY.get("sealed") or {})
    if declared or sealed:
        return f"legacy-status-seal: {sealed}/{declared} legacy row(s) sealed and enforced"
    return ""


def coverage_verdict() -> int | None:
    """3 (NOT_RUN) when the exemption channel read rows it did not cover.

    A legacy row the overlay carries and the seal does not name is a row the
    pattern scan ran WITHOUT. That is the channel evaluating less than the
    registry it read, so it is NOT_RUN — unless the manifest itself has a
    finding, which is already a failure (the caller keeps that verdict).
    """
    if problems():
        return None
    if LEGACY.get("unsealed"):
        return 3
    return None


def details() -> str:
    """Multi-line detail for the gate report: the blocker or the seal defects."""
    if problems():
        return "\nlegacy-status-seal: " + "; ".join(sorted(set(problems())))
    unsealed = list(LEGACY.get("unsealed") or [])
    if unsealed:
        return ("\nlegacy-status-seal: not covered by the seal — " +
                "; ".join(unsealed))
    return ""


def finish(name: str, gate_exit: int, **finish_args) -> int:
    """Emit the run report and return the NEXT exit code (the caller exits).

    ``gate_exit`` is the ordinary verdict (gate_common.exit_code_for). The
    exemption NOT_RUN is chosen only when no real finding outranks it.
    """
    verdict = 1 if problems() else gate_exit or coverage_verdict() or 0
    import gate_report
    return gate_report.finish(
        name, verdict,
        surfaces=scope_note(), details=details(), **finish_args)
