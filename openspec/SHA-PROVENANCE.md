# SHA provenance for OpenSpec packages

Every openspec package pins the exact revisions it was authored against and
derived from: an `authored-at` timestamp and full-SHA citations. A package
without pinned provenance cannot show what its claims were checked against,
and a gate that does not check this file leaves provenance unwired. The
spec-index gate enforces both: a section per active package, and full 40-hex
SHAs only — an abbreviated SHA is not provenance.

Format per package: one `## <change-package-id>` section with `Authored-at`,
`Authored-against` (the full 40-hex SHA of the tree the package was written
on) and `Citations` (each a full SHA plus what it is being cited as). Relative
or abbreviated SHAs are not provenance.

Sections for packages that landed before this policy existed are derived from
git first-appearance: `Authored-at` is the landing date and `Authored-against`
is the parent of the landing commit. They pin what history can prove, not a
contemporaneous hand-pin; packages authored from now on are pinned at authoring
time. Archived packages under `openspec/changes/archive/` predate the policy
and are out of gate scope.

## add-collaborative-slices

- **Authored-at:** 2026-12-28
- **Authored-against:** `2ecab5a0af4b26d07c58fcb34234e0bef296b47a`
  (AIGGP-Agentic-Framework `main`, the base this feature is added on)

### Citations

- `2ecab5a0af4b26d07c58fcb34234e0bef296b47a` — AIGGP base revision the
  collaborative-slices source, docs, templates and tests are written against;
  every behavioral claim in the package was exercised in a checkout of this
  tree plus the feature's own uncommitted files.
- `ec619e1a3a83a288b0c062dbc7fbbdd902c9db71` — RUSTILIO engine project seed,
  lineage only. The multi-writer collaboration design originated as
  uncommitted work in that project; nothing in this package claims that the
  design or its implementation exists in that commit.

No nvdriver, driver or device revision is cited or pinned anywhere in this
package; the feature is coordination tooling and touches no device surface.

## 2026-12-02-ci-daemon-token-lifetime

- **Authored-at:** 2026-12-02 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `51fcd40fde97682fa7f42b3e372e85fafc5a1316`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `51fcd40fde97682fa7f42b3e372e85fafc5a1316` — derived authored-against tree (parent of the landing commit).
- `5189582e6708a4c71bf68e22268a881d561e435a` — first commit that carried this package (landed-in citation).

## 2026-12-02-go-source-marker-traceability

- **Authored-at:** 2026-12-02 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `6bf492a4873fb75f2d554a46809af5f105361c20`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `6bf492a4873fb75f2d554a46809af5f105361c20` — derived authored-against tree (parent of the landing commit).
- `3490f863e98d554c9ad7fa886f84da09db5b2e65` — first commit that carried this package (landed-in citation).

## 2026-12-07-digest-followups

- **Authored-at:** 2026-12-08 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `e305b125b7ee93077e37c19f70b57d6b9949b246`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `e305b125b7ee93077e37c19f70b57d6b9949b246` — derived authored-against tree (parent of the landing commit).
- `25dc29b2e6bb3dfdb89d29c41e0188a04e006aaa` — first commit that carried this package (landed-in citation).

## 2026-12-26-topology-hygiene-gate

- **Authored-at:** 2026-12-26 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `df9cb487af6b4d33ab37ead1189af6c895825b14`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `df9cb487af6b4d33ab37ead1189af6c895825b14` — derived authored-against tree (parent of the landing commit).
- `9c539e2e2d03a315098d4102c7f904c2f599db9d` — first commit that carried this package (landed-in citation).

## add-gitlab-forge-support

- **Authored-at:** 2026-11-27 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `785e372a94e767677de4f112e005d198fdb1e4ce`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `785e372a94e767677de4f112e005d198fdb1e4ce` — derived authored-against tree (parent of the landing commit).
- `bef9b4f0d4f9f9630f418661bcc210d0313e0c03` — first commit that carried this package (landed-in citation).

## audit-aiggp-future-readiness

- **Authored-at:** 2026-12-10 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `9ba24745fda217db023326be712ef338de84b3b8`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `9ba24745fda217db023326be712ef338de84b3b8` — derived authored-against tree (parent of the landing commit).
- `d64375dd6fca552c9d482c5007ef4a2ea92b3ed3` — first commit that carried this package (landed-in citation).

## audit-bank-ai-tooling-platform-fit

- **Authored-at:** 2026-11-27 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `785e372a94e767677de4f112e005d198fdb1e4ce`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `785e372a94e767677de4f112e005d198fdb1e4ce` — derived authored-against tree (parent of the landing commit).
- `bef9b4f0d4f9f9630f418661bcc210d0313e0c03` — first commit that carried this package (landed-in citation).

## dg-06-art-evolution-external-proof

- **Authored-at:** 2026-11-27 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `785e372a94e767677de4f112e005d198fdb1e4ce`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `785e372a94e767677de4f112e005d198fdb1e4ce` — derived authored-against tree (parent of the landing commit).
- `bef9b4f0d4f9f9630f418661bcc210d0313e0c03` — first commit that carried this package (landed-in citation).

## dg09-gitlab-runner-live-monitoring

- **Authored-at:** 2026-11-27 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `785e372a94e767677de4f112e005d198fdb1e4ce`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `785e372a94e767677de4f112e005d198fdb1e4ce` — derived authored-against tree (parent of the landing commit).
- `bef9b4f0d4f9f9630f418661bcc210d0313e0c03` — first commit that carried this package (landed-in citation).

## dg19-fail-closed-fleet-enrollment-token

- **Authored-at:** 2026-11-27 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `785e372a94e767677de4f112e005d198fdb1e4ce`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `785e372a94e767677de4f112e005d198fdb1e4ce` — derived authored-against tree (parent of the landing commit).
- `bef9b4f0d4f9f9630f418661bcc210d0313e0c03` — first commit that carried this package (landed-in citation).

## harden-template-runner-portability

- **Authored-at:** 2026-11-27 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `785e372a94e767677de4f112e005d198fdb1e4ce`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `785e372a94e767677de4f112e005d198fdb1e4ce` — derived authored-against tree (parent of the landing commit).
- `bef9b4f0d4f9f9630f418661bcc210d0313e0c03` — first commit that carried this package (landed-in citation).

## provision-exact-corruption-reviews

- **Authored-at:** 2026-11-27 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `96528c4155d49dfbff1ce7f3a618788af4b2cbd4`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `96528c4155d49dfbff1ce7f3a618788af4b2cbd4` — derived authored-against tree (parent of the landing commit).
- `089180626756df140bef879002dadbef8fa544f7` — first commit that carried this package (landed-in citation).

## qualify-ci-token-readbacks

- **Authored-at:** 2026-12-02 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `1a722fd63e6ed0d5c48f03c843ebe6a632b4b066`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `1a722fd63e6ed0d5c48f03c843ebe6a632b4b066` — derived authored-against tree (parent of the landing commit).
- `040c97879c2badafa3725f5c8b93a87e48bc4caf` — first commit that carried this package (landed-in citation).

## qualify-sweep-hardening

- **Authored-at:** 2026-12-02 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `d9d959844e4a0b93284d283ce9baeba1cde63533`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `d9d959844e4a0b93284d283ce9baeba1cde63533` — derived authored-against tree (parent of the landing commit).
- `03f871a3f7e3dea66b7491e2327d470139cb1b80` — first commit that carried this package (landed-in citation).

## qualify-v1.4.3-go-marker-release

- **Authored-at:** 2026-12-02 (derived from first appearance in git history; no
  contemporaneous hand-pinned record was kept for pre-policy packages)
- **Authored-against:** `1481ee3b74fbb205c021cd2bc4e18e8963c6cfc4`
  (tree the package first landed on — the parent of its landing commit;
  derived from history, not hand-pinned at authoring time)

### Citations

- `1481ee3b74fbb205c021cd2bc4e18e8963c6cfc4` — derived authored-against tree (parent of the landing commit).
- `d9d959844e4a0b93284d283ce9baeba1cde63533` — first commit that carried this package (landed-in citation).

## scoped-writer-queue

- **Authored-at:** 2027-01-01
- **Authored-against:** `6616fd9045cf7603915d11befe3c22e72a1ee14b`

### Citations

- `6616fd9045cf7603915d11befe3c22e72a1ee14b` — existing atomic retirement, scope metadata and CI concurrency contract.

## merge-discipline-for-agent-work

- **Authored-at:** 2026-12-30 (derived from the first commit carrying the package).
- **Authored-against:**  `d0bc5fd44c7a921dd9db4266b9cd1071259a31d2` (parent of the first package commit).

### Citations

-  `3fadb80e19b4a50d85c586315c36246ba34c643a` — first commit carrying the proposal, tasks and collaborative-slices delta.

## gpu-hybrid-workflow

- **Authored-at:** 2027-01-01
- **Authored-against:** `961ff0b59ca336c68c5b9bd3062b91c99e54a977`
  (AIGGP origin/main tree from which this change branch was created).

### Citations

- `961ff0b59ca336c68c5b9bd3062b91c99e54a977` — authored-against tree.

## podman-runner-capability

- **Authored-at:** 2027-01-02
- **Authored-against:** `961ff0b59ca336c68c5b9bd3062b91c99e54a977`
  (AIGGP origin/main tree from which this change branch was created).

### Citations

- `961ff0b59ca336c68c5b9bd3062b91c99e54a977` — authored-against tree.
