"""hub.adapters — the adapters-and-loops contract (adapters-and-loops spec).

Two contracts, one principle: **identity is preserved through ingestion, and
a loop cannot promote its own prior output as a verdict.**

- **adapter-01 (identity-preserving ingestion)** — external tool results are
  ingested with tool identity, version, and raw output reference; they are
  never re-issued as AIGGP-originated findings. An evidence query on an
  ingested result shows the original tool identity and version.
- **adapter-02 (agent-loop verdict contract, AIGGP-02)** — coding-agent
  loops consume promote/halt verdicts keyed to subject digests. A verdict
  whose subject digest is one of the loop's OWN prior outputs is
  self-certification: it is refused as a verdict and the change re-enters as
  a new unverified subject.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Iterable

# spec: adapter-01, adapter-02

ORIGIN_EXTERNAL = "external"
ORIGIN_AIGGP = "aiggp"
ORIGIN_UNVERIFIED = "unverified"

VERDICT_PROMOTE = "promote"
VERDICT_HALT = "halt"


def subject_digest(raw_output: str | bytes) -> str:
    """The subject digest a verdict is keyed to: the sha256 of the raw
    output (the exact bytes the tool produced)."""
    data = raw_output.encode() if isinstance(raw_output, str) else raw_output
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class ToolFinding:
    """An ingested external tool result (adapter-01)."""
    tool: str                 # the tool identity — never rewritten
    version: str              # the tool version — never rewritten
    raw_output_ref: str       # the reference to the raw output
    subject_digest: str       # sha256 of the raw output
    origin: str = ORIGIN_EXTERNAL


def ingest_tool_result(tool: str, version: str, raw_output_ref: str,
                       raw_output: str | bytes) -> ToolFinding:
    """Ingest one external tool result with identity, version, and raw
    output reference preserved (adapter-01). The finding is NOT re-issued as
    an AIGGP-originated finding: origin stays `external`."""
    if not tool or not version:
        raise ValueError("tool identity and version are required")
    if not raw_output_ref:
        raise ValueError("a raw output reference is required")
    return ToolFinding(
        tool=tool,
        version=version,
        raw_output_ref=raw_output_ref,
        subject_digest=subject_digest(raw_output),
        origin=ORIGIN_EXTERNAL,
    )


def evidence_for(finding: ToolFinding) -> dict:
    """The evidence view of an ingested result (the adapter-01 scenario):
    the ORIGINAL tool identity and version, never an AIGGP rewrite."""
    return {
        "tool": finding.tool,
        "version": finding.version,
        "raw_output_ref": finding.raw_output_ref,
        "subject_digest": finding.subject_digest,
        "origin": finding.origin,
        "aiggp_originated": finding.origin == ORIGIN_AIGGP,
    }


class LoopVerdictContract:
    """The AIGGP-02 contract (adapter-02).

    Loops consume promote/halt verdicts keyed to subject digests. The
    contract refuses self-certification: a verdict whose subject digest is
    one of the loop's own prior outputs is not a verdict — the change it
    claims re-enters as a new unverified subject.
    """

    def __init__(self, aiggp_issued: Iterable[str] = ()) -> None:
        # The digests the AIGGP side actually issued (the verdict source of
        # truth) — a promote/halt is honored only against these.
        self._issued: set[str] = set(aiggp_issued)

    def register_aiggp_finding(self, digest: str) -> None:
        self._issued.add(digest)

    def consume(self, subject_digest_: str, verdict: str,
                loop_prior_outputs: Iterable[str] = ()) -> dict:
        """Consume one promote/halt verdict keyed to a subject digest.

        Returns the contract's decision:
        - `honored` — the verdict is honored (promote/halt) against a
          digest the AIGGP side issued and the loop did not produce.
        - `self-certification` — the subject digest is one of the loop's
          own prior outputs: the verdict is refused and the change re-enters
          as a new unverified subject.
        - `unkeyed` — the digest is neither issued nor loop-produced: the
          verdict has no subject to bind to.
        """
        if verdict not in (VERDICT_PROMOTE, VERDICT_HALT):
            raise ValueError(f"unknown verdict: {verdict!r}")
        if subject_digest_ in set(loop_prior_outputs):
            return {
                "decision": "self-certification",
                "subject_digest": subject_digest_,
                "verdict": verdict,
                "reentry": "unverified",
            }
        if subject_digest_ in self._issued:
            return {
                "decision": "honored",
                "subject_digest": subject_digest_,
                "verdict": verdict,
                "reentry": None,
            }
        return {
            "decision": "unkeyed",
            "subject_digest": subject_digest_,
            "verdict": verdict,
            "reentry": "unverified",
        }
