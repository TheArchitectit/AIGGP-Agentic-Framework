## ADDED Requirements

### Requirement: The artifact names the requirement
<!-- id: rule-proof-05 -->

A gap-manifest implementation entry SHALL cite an artifact whose content
references the requirement id — the document-side marker. A citation whose
artifact never names the requirement is a bare claim and SHALL NOT prove.

#### Scenario: the artifact names the requirement
- WHEN the cited artifact's text contains the requirement id
- THEN the entry's citation is content-bound

#### Scenario: an artifact that never names the requirement fails
- WHEN the cited artifact's text omits the requirement id
- THEN the requirement is not proven and the gate fails

### Requirement: The manifest's entries carry an independent acceptance
<!-- id: rule-proof-06 -->

The gap manifest SHALL carry an acceptance claim: a sealed claim in the
verification claim format, at state VERIFIED with an independent
verification record, bound to a digest of the entries. The claim is the
audit role's truth check — the writer SHALL NOT self-certify it.

#### Scenario: the acceptance holds
- WHEN the claim binds the current entries digest and records the independent verification
- THEN the entries' citations are accepted

#### Scenario: the acceptance is missing or self-certified
- WHEN the manifest carries no claim, or the claim is verified without an independent record
- THEN every entry's proof is void and the gate fails

#### Scenario: the acceptance is stale
- WHEN the entries changed after the claim was verified
- THEN the gate refuses until a fresh claim is sealed
