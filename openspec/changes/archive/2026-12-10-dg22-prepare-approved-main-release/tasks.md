# Tasks

## 1. Rehearse the current gate

- [x] 1.1 Capture the exact main CI failure and validate this change using OpenSpec 1.14.3 strict.
- [x] 1.2 Replay the actual Verify release coverage workflow step against isolated positive and negative fixture repositories, including only-generated and mixed diffs. Record command outcomes and ref preservation.

## 2. Prepare release metadata

- [x] 2.1 Record approval for the selected version, reviewed notes, and candidate source revision.
- [x] 2.2 Prepare reviewed version and changelog changes and verify the applicable prepublication gates.

## 3. Verify release and reconcile the change

- [x] 3.1 After the authorized owner releases the reviewed source, verify the annotated tag target and GitHub Release. The December 1 readback identifies both published objects for v1.4.0. The owner's approval record is tracked separately in 2.1. [Release evidence](evidence.md#published-v140).
- [x] 3.2 Independently review the evidence. Update the relevant OpenSpec and audit records, run strict validation and traceability, and archive when complete.
