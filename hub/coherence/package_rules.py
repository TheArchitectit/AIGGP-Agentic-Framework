# // spec: coh-pkg-02, coh-pkg-03, coh-pkg-04, coh-pkg-05
"""Package-content rules behind `package.resolve`: the normative/informative
classifier, structural duplicate-assertion-ID validation, the frozen import
closure, the full archive digest, and the detached-approval verification hook.

Why these live together: they are the repository-facing rules of package
validation (repository-supplied content is untrusted), while `package.py`
stays the orchestrator that assembles the canonical identity.

Frozen closure convention (coh-pkg-04): an import entry names
`package_id` + the resolved `package_digest` of the imported package (the
package schema's importEntry carries no location). The imported package's
content is materialized under the importing package at
`closure/<package_id>/` — a directory containing that package's own
`package.json` and content — so the whole closure is INSIDE the frozen
package tree and cannot be re-pointed at a mutable reference at evaluation
time. The closure is resolved recursively; every imported package's own
imports are resolved and verified the same way.

Archive digest (coh-pkg-03): `package_digest` covers exactly the normalized
manifest and the normative file closure. The full archive digest
(`archive/v1`) covers every regular, non-symlink file in the package tree —
normative, informative and unlisted commentary — so informative content is
digestible SEPARATELY and an informative-only change moves only the archive
digest.

Approval (coh-pkg-02, coh-pkg-05): approval is a detached control-plane record
binding (package digest, authority, repository scope, validity window) — the
package itself carries no self-referential approval field, and a manifest that
declares one is rejected. Because the record binds the resolved package
digest, any reclassification or content change moves the digest and thereby
invalidates approval.
"""
import json
import re
from datetime import datetime
from pathlib import Path

from . import canon

# Frozen closure location (see module docstring).
CLOSURE_DIR = "closure"

# Directories never scanned for classifier/omission/archive purposes.
_SKIP_DIRS = frozenset({CLOSURE_DIR, "__pycache__"})

# A text file is requirement-bearing when it carries the OpenSpec requirement
# vocabulary: a Requirement heading, a requirement-id marker, or a Scenario
# block heading. Narrow on purpose: prose words like "must" do not qualify.
_TEXT_MARKERS = (
    re.compile(r"^#{2,4}\s*Requirement[:\s]", re.MULTILINE),
    re.compile(r"^<!--\s*id:\s*[a-z0-9]", re.MULTILINE),
    re.compile(r"^#{2,4}\s*Scenario[:\s]", re.MULTILINE),
)

APPROVAL_FIELDS = ("package_digest", "authority", "repository_scope",
                   "valid_from", "valid_until")


class PackageRuleError(ValueError):
    """A structural package violation (invalid-package class)."""


# --- normative/informative classifier (coh-pkg-05) ---------------------------

def _assertion_shaped(doc) -> bool:
    """Does this JSON document declare assertion-level requirements?"""
    if isinstance(doc, list):
        return any(_assertion_shaped(item) for item in doc)
    if not isinstance(doc, dict):
        return False
    return ("requirement_refs" in doc
            or ("id" in doc and ("requirement" in doc or "evaluator" in doc)))


def requirement_bearing(path: Path) -> bool:
    """Classifier rules: does this file contain normative requirements?

    JSON/YAML documents qualify when they carry assertion-level requirement
    fields; text files qualify when they carry Requirement/id/Scenario
    markers. The classifier is what makes "declared informative" auditable —
    a repository can name any file informative, but not a requirement-bearing
    one.
    """
    try:
        data = path.read_bytes()
    except OSError:
        return False
    suffix = path.suffix.lower()
    if suffix in (".json", ".yaml", ".yml"):
        try:
            doc = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return False
        return _assertion_shaped(doc)
    text = data.decode("utf-8", errors="replace")
    return any(pat.search(text) for pat in _TEXT_MARKERS)


def _walk_tree(root_p: Path):
    """Yield (path, relpath) for every regular non-symlink file in the tree.

    Symlinked entries are never read here (repository-supplied links can point
    at host content; coh-sec-01's containment rule), and the frozen closure is
    excluded — imported packages validate their own trees recursively.
    """
    for fp in sorted(root_p.rglob("*")):
        rel = fp.relative_to(root_p)
        if any(part in _SKIP_DIRS or part.startswith(".") for part in rel.parts):
            continue
        if not fp.is_file() or fp.is_symlink():
            continue
        yield fp, rel


def check_normative_boundary(root_p: Path, inventory: list) -> None:
    """Classifier + inventory-completeness rules (coh-pkg-05).

    * a requirement-bearing file declared informative is a structural
      violation, the offending file named;
    * a requirement-bearing file omitted from the authenticated inventory is
      a structural violation, the offending file named.
    """
    for entry in inventory:
        if entry.get("kind") != "informative":
            continue
        rel = str(entry.get("path"))
        fp = root_p / rel
        if fp.is_file() and not fp.is_symlink() and requirement_bearing(fp):
            raise PackageRuleError(
                f"structural violation: {rel} contains normative requirements "
                f"but is declared informative — a normative file cannot be "
                f"reclassified as informative (coh-pkg-05)")
    listed = {str(e.get("path")) for e in inventory}
    for fp, rel in _walk_tree(root_p):
        if str(rel) == "package.json" or str(rel) in listed:
            continue
        if requirement_bearing(fp):
            raise PackageRuleError(
                f"structural violation: {rel} contains normative requirements "
                f"but is omitted from the authenticated normative inventory "
                f"(coh-pkg-05)")


# --- structural duplicate assertion IDs (coh-pkg-02) ------------------------

def _assertion_docs(path: Path):
    """(doc_id, canonical doc bytes) for each assertion-shaped document."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    docs = doc if isinstance(doc, list) else [doc]
    out = []
    for item in docs:
        if _assertion_shaped(item) and isinstance(item.get("id"), str):
            out.append((item["id"], canon.canon(item)))
    return out


def check_duplicate_ids(normative_files: list) -> None:
    """Unique assertion IDs across the normative closure (coh-pkg-02).

    Contradictory and byte-identical duplicates are BOTH structural
    violations with distinct stable reason codes — identical duplicates are
    reported, never silently merged.
    """
    seen: dict = {}
    for fp in normative_files:
        for aid, canonical in _assertion_docs(fp):
            seen.setdefault(aid, []).append((fp, canonical))
    for aid, occurrences in sorted(seen.items()):
        if len(occurrences) < 2:
            continue
        paths = sorted(str(fp.name) for fp, _ in occurrences)
        identical = len({c for _fp, c in occurrences}) == 1
        code = ("duplicate-assertion-id-identical"
                if identical else "duplicate-assertion-id-conflicting")
        kind = ("byte-identical content (reported, not merged)"
                if identical else "conflicting content")
        raise PackageRuleError(
            f"structural violation: {code}: assertion id {aid!r} defined "
            f"{len(occurrences)} times ({', '.join(paths)}) with {kind}")


# --- frozen import closure (coh-pkg-04) -------------------------------------

def resolve_import_closure(root_p: Path, imports: list, stack: list,
                           resolve_package) -> list:
    """Resolve the ENTIRE frozen import closure to digested content.

    Every import resolves to `closure/<package_id>/` content, is recursively
    resolved and verified against its recorded digest (a mismatch records
    expected AND actual), and a cycle in the declared import graph is named
    and rejected before anything evaluates.
    """
    resolved = []
    for imp in imports or []:
        if not isinstance(imp, dict):
            raise PackageRuleError(f"malformed import entry: {imp!r}")
        pid = imp.get("package_id")
        if not pid or not isinstance(pid, str):
            raise PackageRuleError(f"import entry has no package_id: {imp!r}")
        recorded = imp.get("digest")
        if not recorded:
            raise PackageRuleError(
                f"import {pid!r} has no resolved digest; "
                "imports must be frozen before evaluation")
        if pid in stack:
            raise PackageRuleError(
                f"invalid package: import cycle: {' -> '.join(stack + [pid])}")
        content = root_p / CLOSURE_DIR / pid
        if not (content / "package.json").is_file():
            raise PackageRuleError(
                f"import {pid!r} resolves to no content in the frozen "
                f"closure ({CLOSURE_DIR}/{pid}/package.json is absent); "
                "imports must resolve to digested content before evaluation")
        sub = resolve_package(str(content), stack + [pid])
        actual = sub["package_digest"]
        if actual != recorded:
            raise PackageRuleError(
                f"import digest mismatch for {pid!r}: expected {recorded}, "
                f"actual {actual}")
        resolved.append({"package_id": pid, "digest": recorded})
    return resolved


# --- full archive digest (coh-pkg-03) ---------------------------------------

def archive_digest(root_p: Path) -> str:
    """Digest of the FULL package archive: every regular non-symlink file.

    Separate from the normative package digest so informative content is
    digestible on its own (its changes move this digest and only this one).
    """
    parts = []
    for fp, rel in _walk_tree(root_p):
        parts.append(canon.canon({
            "path": str(rel),
            "digest": canon.digest_bytes("file/v1", fp.read_bytes()),
        }))
    return canon.digest("archive/v1", b"".join(parts))


# --- detached approval (coh-pkg-02, coh-pkg-05) -----------------------------

def _parse_time(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as e:
        raise PackageRuleError(
            f"detached approval record has unparseable {field}: {value!r}") from e
    if parsed.tzinfo is None:
        raise PackageRuleError(
            f"detached approval record {field} lacks a timezone offset: {value!r}")
    return parsed


def verify_detached_approval(record: dict, package_digest: str, *,
                             evaluation_time: str,
                             repository_scope: str = None) -> str:
    """The detached-approval verification hook.

    Approval is a control-plane record binding (package digest, authority,
    repository scope, validity window) — never a repository-declared field.
    The record is accepted only for the EXACT resolved package digest it
    binds, inside its validity window, for its repository scope; a package
    whose digest moved (reclassification, content change) has no approval.
    """
    if not isinstance(record, dict):
        raise PackageRuleError("detached approval record must be an object")
    missing = [f for f in APPROVAL_FIELDS if not record.get(f)]
    if missing:
        raise PackageRuleError(
            f"detached approval record missing field(s): {', '.join(missing)}")
    if record["package_digest"] != package_digest:
        raise PackageRuleError(
            "approval invalid for this package: the detached approval binds "
            f"{record['package_digest']} but the resolved package digest is "
            f"{package_digest} (a reclassification or content change "
            "invalidates approval)")
    if repository_scope is not None and record["repository_scope"] != repository_scope:
        raise PackageRuleError(
            f"approval scope mismatch: the record is scoped to "
            f"{record['repository_scope']!r}, not {repository_scope!r}")
    start = _parse_time(record["valid_from"], "valid_from")
    end = _parse_time(record["valid_until"], "valid_until")
    now = _parse_time(evaluation_time, "evaluation_time")
    if not (start <= now <= end):
        raise PackageRuleError(
            f"approval not valid at {evaluation_time}: window is "
            f"{record['valid_from']} .. {record['valid_until']}")
    return record["package_digest"]
