# Tasks

- [x] 1.1 Read both disagreement surfaces first-hand: the hub's status enum in
  `scripts/failure_registry_check.py` and the merged read in
  `scripts/gate_overlay.py`, plus the pattern-side filter in
  `scripts/regression_diff.py`. Confirm the writers cannot emit `open`
  (`scripts/log_failure.py` STATUSES), so a legacy row can only be a hand edit.
- [x] 1.2 Land the seal contract in `scripts/legacy_status.py`, its I/O in
  `scripts/legacy_seal_io.py`, and the reviewed-source proof in
  `scripts/legacy_provenance.py` (full 40-hex `base_commit`, strict prior
  ancestor of HEAD, registry blob digest, and the row's raw line recomputed
  from that blob).
- [x] 1.3 Read the seal through every consumer: the hygiene gate's status
  enum, `gate_overlay.resolve_registry` (EFFECTIVE-status filter), the two
  regression loaders, and the session advice.
- [x] 1.4 Behavioral controls on disposable consumer trees for both real
  checkers: sealed row accepted / unsealed rejected / wrong `fix_commit`
  rejected / bundled row rejected / edited bytes rejected / seal that cannot
  grow / stale entry / reviewed-source refusal / the sealed row's pattern
  blocking re-added code / no vacuous green.
- [x] 1.5 Replay the integrated consumer's historical rows through the real
  merged read and the hygiene gate (read-only, no consumer write).
- [ ] 1.6 Independent audit in a separate session, and the consumer-side pin
  bump (lead-owned: the pin files, both workflow refs, the gate-suite row).
