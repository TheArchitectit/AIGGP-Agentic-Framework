# Evidence plan

Batch-014 is the first bounded review for this qualification package. It
records the live main head, the recovered historical range, exact source/test
markers, two clean 29-test runs, a nine-fixture full-document replay digest,
four row findings, and a shared receipt finding. The evidence validator seals
the five finding objects. The batch manifest separately hashes the raw
disposition JSONL, receipt JSON, and evidence-manifest bytes because those
outer files are not objects inside the evidence bundle.

The current receipt records that the expected manifest seal accepts, a wrong
expected seal rejects, individual finding mutations reject, and mutations of
the outer receipt/disposition require the batch manifest raw-byte checks. No
state transition is proposed. The remaining contract and safety controls are
explicit blockers, not inferred closure.
