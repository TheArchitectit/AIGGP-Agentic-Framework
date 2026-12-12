# spec-state-ledger Specification

## ADDED Requirements

### Requirement: The regeneration discovers specs in both layouts
<!-- id: spec-state-15 -->
`regenerate_openspec.py` SHALL discover spec files through the same discovery
the traceability, proof and spec-state gates use: the standard layout
(`openspec/specs/...` plus active change deltas) and the docs-tree layout
(`docs/openspec/specs/...`). A tree whose specs live only under
`docs/openspec/specs/` SHALL NOT be reported as having nothing to regenerate.
The tool SHALL name the discovered count; an empty tree SHALL still exit 3.

#### Scenario: a docs-tree repo runs the ceremony
- **WHEN** `regenerate_openspec.py --root <repo>` runs against a repository whose published specs are under `docs/openspec/specs/`
- **THEN** the tool discovers those spec files and does not report NOT_RUN

#### Scenario: an empty tree
- **WHEN** the tree carries no spec files in either layout
- **THEN** the tool exits 3 and says the scan was empty, never that the tree is regenerated

#### Scenario: an active change delta
- **WHEN** a capability exists only as an active change's spec delta
- **THEN** the discovery includes it, and archived change specs are excluded

| Requirement | Status | Implementation | Verification |
| --- | --- | --- | --- |
| `spec-state-15` (The regeneration discovers specs in both layouts) | **EXERCISED** | `scripts/regenerate_openspec.py` | `tests/test_regenerate_discovery.py` |
