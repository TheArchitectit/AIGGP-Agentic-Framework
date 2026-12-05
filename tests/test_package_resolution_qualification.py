# // spec: coh-pkg-01, coh-pkg-02, coh-pkg-03, coh-pkg-04, coh-pkg-05
"""DG02-U-085..089 qualification — package resolution rows (batch-008 gaps).

Real calls only: every control drives `hub.coherence.package.resolve` or the
COMPLETE service (`python3 -m hub.coherence --request`) against real synthetic
packages on disk (R9: all fixtures synthetic). Row-bound to the sealed
conjuncts:

  coh-pkg-01  missing-package adoption-policy + moving-reference scenarios
              exercised END-TO-END through the service entry point;
  coh-pkg-02  two normative files with identical vs conflicting assertion IDs,
              and declared approval state, proven at package level;
  coh-pkg-03  normative digest stability for informative changes AND the full
              archive digest behavior established separately;
  coh-pkg-04  the ENTIRE frozen import closure resolved to content (missing
              imports, digest mismatches with expected+actual, named cycles,
              nested closures) — through resolve() and the full service;
  coh-pkg-05  normative/informative classifier rejection and authenticated
              (detached) approval handling.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hub.coherence import canon, package, package_rules
from tests.fixtures.coherence import fixtures as fx

REPO = Path(__file__).resolve().parent.parent


# --- synthetic package builder (R9) -----------------------------------------

def _file_digest(data: bytes) -> str:
    return canon.digest_bytes("file/v1", data)


def _mkpkg(pkg: Path, *, files: dict, inventory: list = None,
           imports: list = None, manifest_extra: dict = None,
           package_id: str = "com.test.qual") -> Path:
    """Write a synthetic package INTO `pkg`; returns `pkg`.

    `files` maps relative paths to bytes. `inventory` entries omit `digest`
    (computed honestly) unless the caller supplies one.
    """
    for rel, data in files.items():
        fp = pkg / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_bytes(data)
    if inventory is None:
        inventory = [{"path": rel, "kind": "normative",
                      "digest": _file_digest(data)}
                     for rel, data in sorted(files.items())]
    else:
        inventory = [dict(e, digest=e.get("digest") or
                          _file_digest(files[e["path"]]))
                     for e in inventory]
    manifest = {
        "schema_version": "devgate.openspec.package/v1",
        "package_id": package_id,
        "package_version": "2026.12.05",
        "normative_inventory": inventory,
        "imports": imports or [],
    }
    if manifest_extra:
        manifest.update(manifest_extra)
    (pkg / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    return pkg


_ADOC = {
    "id": "product.identity", "version": 1,
    "requirement_refs": ["prod-identity-01"],
    "owner": "portfolio-owner",
    "requirement": "docs name the approved product",
    "subjects": [{"kind": "file", "path": "README.md"}],
    "evaluator": {"id": "devgate.builtin.identity-consistency",
                  "digest": "sha256:" + "a" * 64},
    "parameters": {"approved_value_ref": "package:product.identity.name"},
    "severity": "high", "dependencies": [],
    "finding_key": ["assertion_id", "subject_location", "violation_class"],
    "evidence": {"retention_days": 365},
}


def _adoc(aid="product.identity", req="docs name the approved product"):
    doc = dict(_ADOC, id=aid, requirement=req)
    return json.dumps(doc).encode("utf-8")


def _closure_pkg(importer: Path, pid: str, files: dict, imports: list = None,
                 manifest_extra: dict = None) -> Path:
    """Materialize an import at <importer>/closure/<pid>/ (see package_rules).

    Built in a holder directory first so the closure tree assembles exactly
    as a frozen archive would carry it.
    """
    holder = importer.parent / f"holder-{pid}-{importer.name}"
    pkg = _mkpkg(holder, files=files, imports=imports,
                 manifest_extra=manifest_extra, package_id=pid)
    target = importer / "closure" / pid
    target.parent.mkdir(parents=True, exist_ok=True)
    pkg.rename(target)
    return target


# --- service runner (complete entry point) ---------------------------------

class ServiceRun:
    def __init__(self, req: Path):
        self.out_dir = Path(json.loads(req.read_text(encoding="utf-8"))["outputs"])
        proc = subprocess.run(
            [sys.executable, "-m", "hub.coherence", "--request", str(req)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=str(REPO),
            env={**os.environ, "PYTHONPATH": str(REPO), **fx.cli_env()})
        self.returncode = proc.returncode
        self.stdout, self.stderr = proc.stdout, proc.stderr
        result = self.out_dir / "result.json"
        self.envelope = (json.loads(result.read_text(encoding="utf-8"))
                         if result.exists() else None)


def _service_world(td: Path):
    """A complete fixture world (subject/policy/context/package/request)."""
    return fx.build_root(td / "world", stage=1)


def _openspec_digest(envelope: dict) -> str:
    """Recorded openspec digest from either envelope shape (success carries
    identities at the top level, the error envelope nests them)."""
    if "identities" in envelope:
        return envelope["identities"]["openspec_digest"]
    return envelope["openspec_digest"]


def _retarget_openspec(req_path: Path, pkg_root: Path, expected: str = None):
    req = json.loads(req_path.read_text(encoding="utf-8"))
    req["openspec"]["root"] = str(pkg_root)
    if expected is not None:
        req["openspec"]["expected_digest"] = expected
    req_path.write_text(json.dumps(req), encoding="utf-8")
    return req


# --- coh-pkg-01: explicit resolution, missing package, moving reference ------

class TestCohPkg01ServiceScenarios(unittest.TestCase):
    def test_missing_package_is_invalid_input_or_fail_never_pass(self):
        # Scenario "missing package": policy requires spec coherence; when no
        # package can be resolved the service returns invalid input (or FAIL),
        # NEVER PASS. Through the complete service entry point.
        with tempfile.TemporaryDirectory() as td:
            req_path, _out = _service_world(Path(td))
            empty = Path(td) / "no-package-here"
            empty.mkdir()
            _retarget_openspec(req_path, empty)
            run = ServiceRun(req_path)
            self.assertEqual(run.returncode, 30, run.stderr)
            self.assertIsNotNone(run.envelope)
            self.assertNotEqual(run.envelope["decision"], "PASS")
            self.assertEqual(run.envelope["decision"], "ERROR")
            self.assertEqual(run.envelope["error"]["class"], "invalid-input")
            self.assertIn("missing package manifest",
                          run.envelope["error"]["reason"])

    def test_the_resolved_content_digest_is_recorded_not_the_moving_name(self):
        # Scenario "moving reference": a branch/tag-like moving name locates
        # the package; the service records and evaluates the RESOLVED CONTENT
        # DIGEST. The same name re-pointed at other content is a different
        # package identity.
        with tempfile.TemporaryDirectory() as td:
            req_path, _out = _service_world(Path(td))
            req = json.loads(req_path.read_text(encoding="utf-8"))
            real_pkg = Path(req["openspec"]["root"])
            expected = req["openspec"]["expected_digest"]
            moving = Path(td) / "moving-head"
            moving.symlink_to(real_pkg, target_is_directory=True)
            _retarget_openspec(req_path, moving, expected)
            run = ServiceRun(req_path)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(_openspec_digest(run.envelope), expected)
            self.assertEqual(run.envelope["decision"], "PASS")

    def test_repointing_the_moving_reference_changes_the_identity(self):
        with tempfile.TemporaryDirectory() as td:
            req_path, _out = _service_world(Path(td))
            req = json.loads(req_path.read_text(encoding="utf-8"))
            real_pkg = Path(req["openspec"]["root"])
            expected = req["openspec"]["expected_digest"]
            # Second package at the same moving name, different content.
            other = Path(td) / "other"
            other.mkdir()
            for fp in sorted(real_pkg.rglob("*")):
                rel = fp.relative_to(real_pkg)
                dest = other / rel
                if fp.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(fp.read_bytes())
            (other / "NOTES.md").write_text("new commentary\n", encoding="utf-8")
            mp = other / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            manifest["package_version"] = "2026.12.06"
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            moving = Path(td) / "moving-head"
            moving.symlink_to(real_pkg, target_is_directory=True)
            _retarget_openspec(req_path, moving, expected)
            moving.unlink()
            moving.symlink_to(other, target_is_directory=True)
            run = ServiceRun(req_path)
            self.assertEqual(run.returncode, 30, run.stderr)
            self.assertNotEqual(run.envelope["decision"], "PASS")
            reason = run.envelope["error"]["reason"]
            self.assertIn("openspec digest mismatch", reason)
            self.assertIn(expected, reason)          # expected named
            other_digest = package.resolve(str(other))["package_digest"]
            self.assertIn(other_digest, reason)      # actual named
            self.assertNotEqual(other_digest, expected)

    def test_expected_digest_matching_is_enforced_at_the_entry_point(self):
        with tempfile.TemporaryDirectory() as td:
            req_path, _out = _service_world(Path(td))
            _retarget_openspec(req_path,
                               Path(json.loads(
                                   req_path.read_text(encoding="utf-8"))
                                   ["openspec"]["root"]),
                               "sha256:" + "0" * 64)
            run = ServiceRun(req_path)
            self.assertEqual(run.returncode, 30, run.stderr)
            self.assertIn("digest mismatch",
                          run.envelope["error"]["reason"])


# --- coh-pkg-02: structural validity + declared approval state ---------------

class TestCohPkg02StructuralValidity(unittest.TestCase):
    def test_conflicting_duplicate_ids_are_invalid_package(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={
                "specs/a.json": _adoc("product.identity", "requirement one"),
                "specs/b.json": _adoc("product.identity", "requirement two"),
            })
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("duplicate-assertion-id-conflicting",
                          str(ctx.exception))
            self.assertIn("product.identity", str(ctx.exception))

    def test_identical_duplicate_ids_are_reported_not_merged(self):
        # Scenario "identical duplicate ID": byte-identical content is a
        # structural violation with a STABLE REASON CODE, not a silent merge.
        with tempfile.TemporaryDirectory() as td:
            same = _adoc("product.identity", "requirement one")
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": same,
                                          "specs/b.json": same})
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("duplicate-assertion-id-identical",
                          str(ctx.exception))
            self.assertIn("not merged", str(ctx.exception))

    def test_conflicting_duplicates_stop_the_service_before_evaluation(self):
        with tempfile.TemporaryDirectory() as td:
            req_path, _out = _service_world(Path(td))
            pkg = Path(json.loads(req_path.read_text(encoding="utf-8"))
                       ["openspec"]["root"])
            (pkg / "specs" / "dup.json").write_bytes(
                _adoc("product.identity", "conflicting second copy"))
            _retarget_openspec(req_path, pkg)
            # The manifest inventory does not list the new file; list it so
            # only the duplicate-ID rule fires.
            mp = pkg / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            manifest["normative_inventory"].append(
                {"path": "specs/dup.json", "kind": "normative",
                 "digest": _file_digest((pkg / "specs" / "dup.json").read_bytes())})
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            run = ServiceRun(req_path)
            self.assertEqual(run.returncode, 30, run.stderr)
            self.assertNotEqual(run.envelope["decision"], "PASS")
            self.assertIn("duplicate-assertion-id-conflicting",
                          run.envelope["error"]["reason"])

    def test_repository_declared_approval_state_is_rejected(self):
        # Declared approval state is a DETACHED control-plane record; a
        # manifest that declares its own approval is a structural violation.
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()},
                         manifest_extra={"approval": {"state": "approved"}})
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("approval", str(ctx.exception))
            self.assertIn("detached", str(ctx.exception))

    def test_detached_approval_binds_the_exact_package_digest(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()})
            digest = package.resolve(str(pkg))["package_digest"]
            record = {
                "package_digest": digest, "authority": "control-plane",
                "repository_scope": "com.test.qual",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_until": "2027-01-01T00:00:00Z",
            }
            bound = package_rules.verify_detached_approval(
                record, digest, evaluation_time="2026-12-05T00:00:00Z",
                repository_scope="com.test.qual")
            self.assertEqual(bound, digest)
            with self.assertRaises(package.PackageError) as ctx:
                package_rules.verify_detached_approval(
                    record, "sha256:" + "9" * 64,
                    evaluation_time="2026-12-05T00:00:00Z")
            self.assertIn("approval invalid", str(ctx.exception))
            self.assertIn(digest, str(ctx.exception))


# --- coh-pkg-03: normative boundary + full archive digest -------------------

class TestCohPkg03ArchiveDigest(unittest.TestCase):
    def test_informative_change_moves_only_the_archive_digest(self):
        # Scenario "narrative note changes": only informative text changes ->
        # the normative package digest remains stable AND the full archive
        # digest changes separately (its behavior is now established).
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()})
            before = package.resolve(str(pkg))
            (pkg / "NOTES.md").write_text("narrative commentary\n",
                                          encoding="utf-8")
            after = package.resolve(str(pkg))
            self.assertEqual(before["package_digest"],
                             after["package_digest"])
            self.assertNotEqual(before["archive_digest"],
                                after["archive_digest"])

    def test_archive_digest_is_stable_for_an_unchanged_tree(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()})
            self.assertEqual(package.resolve(str(pkg))["archive_digest"],
                             package.resolve(str(pkg))["archive_digest"])

    def test_archive_digest_covers_the_full_tree_not_just_the_normative_closure(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={
                "specs/a.json": _adoc(),
                "specs/NOTES.md": b"pure prose commentary\n",
            }, inventory=[
                {"path": "specs/a.json", "kind": "normative"},
                {"path": "specs/NOTES.md", "kind": "informative"},
            ])
            archive_before = package.resolve(str(pkg))["archive_digest"]
            content = b"rewritten informative prose\n"
            (pkg / "specs" / "NOTES.md").write_bytes(content)
            mp = pkg / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            manifest["normative_inventory"][1]["digest"] = _file_digest(content)
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            resolved = package.resolve(str(pkg))
            self.assertNotEqual(archive_before, resolved["archive_digest"])

    def test_reclassification_moves_the_digest_and_invalidates_approval(self):
        # coh-pkg-05's approval-invalidation half: a reclassification (kind
        # flip of a non-requirement-bearing entry) moves the package digest,
        # so a detached approval bound to the old digest no longer binds.
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={
                "specs/a.json": _adoc(),
                "specs/NOTES.md": b"pure prose commentary\n",
            }, inventory=[
                {"path": "specs/a.json", "kind": "normative"},
                {"path": "specs/NOTES.md", "kind": "normative"},
            ])
            before = package.resolve(str(pkg))
            record = {
                "package_digest": before["package_digest"],
                "authority": "control-plane", "repository_scope": "com.test.qual",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_until": "2027-01-01T00:00:00Z",
            }
            package_rules.verify_detached_approval(
                record, before["package_digest"],
                evaluation_time="2026-12-05T00:00:00Z")
            mp = pkg / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            manifest["normative_inventory"][1]["kind"] = "informative"
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            after = package.resolve(str(pkg))
            self.assertNotEqual(before["package_digest"],
                                after["package_digest"])
            with self.assertRaises(package.PackageError) as ctx:
                package_rules.verify_detached_approval(
                    record, after["package_digest"],
                    evaluation_time="2026-12-05T00:00:00Z")
            self.assertIn("approval invalid", str(ctx.exception))


# --- coh-pkg-04: frozen import closure --------------------------------------

class TestCohPkg04ImportClosure(unittest.TestCase):
    def test_missing_import_content_is_invalid_package(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()},
                        imports=[{"package_id": "com.test.dep",
                                  "digest": "sha256:" + "1" * 64}])
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("com.test.dep", str(ctx.exception))
            self.assertIn("frozen closure", str(ctx.exception))

    def test_missing_import_digest_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()},
                        imports=[{"package_id": "com.test.dep"}])
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("no resolved digest", str(ctx.exception))

    def test_import_digest_mismatch_records_expected_and_actual(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()},
                        imports=[{"package_id": "com.test.dep",
                                  "digest": "sha256:" + "1" * 64}])
            _closure_pkg(Path(td) / "pkg", "com.test.dep",
                         {"specs/d.json": _adoc("dep.assertion")})
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            msg = str(ctx.exception)
            self.assertIn("import digest mismatch", msg)
            self.assertIn("sha256:" + "1" * 64, msg)      # expected
            self.assertIn("actual sha256:", msg)           # actual

    def test_import_cycle_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()},
                        imports=[{"package_id": "com.test.dep",
                                  "digest": "sha256:" + "1" * 64}],
                        package_id="com.test.root")
            _closure_pkg(Path(td) / "pkg", "com.test.dep",
                         {"specs/d.json": _adoc("dep.assertion")},
                         imports=[{"package_id": "com.test.root",
                                   "digest": "sha256:" + "2" * 64}])
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            msg = str(ctx.exception)
            self.assertIn("import cycle", msg)
            self.assertIn("com.test.root -> com.test.dep -> com.test.root", msg)

    def test_self_import_cycle_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()},
                        imports=[{"package_id": "com.test.qual",
                                  "digest": "sha256:" + "1" * 64}],
                        package_id="com.test.qual")
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("com.test.qual -> com.test.qual", str(ctx.exception))

    def test_nested_closure_is_resolved_and_verified(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            pkg = _mkpkg(td / "pkg", files={"specs/a.json": _adoc()},
                         imports=[{"package_id": "com.test.b",
                                   "digest": "sha256:" + "b" * 64}],
                         package_id="com.test.root")
            b = _closure_pkg(td / "pkg", "com.test.b", {"specs/b.json": _adoc("b.one")},
                             imports=[{"package_id": "com.test.c",
                                       "digest": "sha256:" + "c" * 64}])
            _closure_pkg(b, "com.test.c",
                         {"specs/c.json": _adoc("c.one")})
            # B's and C's real digests, recorded honestly in their importers.
            c_digest = package.resolve(
                str(b / "closure" / "com.test.c"))["package_digest"]
            b_manifest = json.loads((b / "package.json").read_text(encoding="utf-8"))
            b_manifest["imports"][0]["digest"] = c_digest
            (b / "package.json").write_text(json.dumps(b_manifest), encoding="utf-8")
            b_digest = package.resolve(str(b))["package_digest"]
            root_manifest = json.loads((pkg / "package.json").read_text(encoding="utf-8"))
            root_manifest["imports"][0]["digest"] = b_digest
            (pkg / "package.json").write_text(json.dumps(root_manifest), encoding="utf-8")
            resolved = package.resolve(str(pkg))
            self.assertEqual(resolved["imports"],
                             [{"package_id": "com.test.b", "digest": b_digest}])

    def test_nested_closure_mismatch_is_caught_before_evaluation(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            pkg = _mkpkg(td / "pkg", files={"specs/a.json": _adoc()},
                         imports=[{"package_id": "com.test.b",
                                   "digest": "sha256:" + "b" * 64}],
                         package_id="com.test.root")
            b = _closure_pkg(td / "pkg", "com.test.b", {"specs/b.json": _adoc("b.one")},
                             imports=[{"package_id": "com.test.c",
                                       "digest": "sha256:" + "c" * 64}])
            _closure_pkg(b, "com.test.c",
                         {"specs/c.json": _adoc("c.one")})
            # The depth-2 mismatch fires while the closure resolves — before
            # the depth-1 digest comparison, before any evaluation.
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("com.test.c", str(ctx.exception))
            self.assertIn("import digest mismatch", str(ctx.exception))

    def test_the_full_service_stops_on_a_dangling_import(self):
        # The batch probe ran package.resolve only; this row's conjunct
        # demands the FULL SERVICE stop before evaluation.
        with tempfile.TemporaryDirectory() as td:
            req_path, _out = _service_world(Path(td))
            pkg = Path(json.loads(req_path.read_text(encoding="utf-8"))
                       ["openspec"]["root"])
            mp = pkg / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            manifest["imports"] = [{"package_id": "com.test.absent",
                                    "digest": "sha256:" + "1" * 64}]
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            run = ServiceRun(req_path)
            self.assertEqual(run.returncode, 30, run.stderr)
            self.assertNotEqual(run.envelope["decision"], "PASS")
            self.assertIn("com.test.absent", run.envelope["error"]["reason"])
            self.assertEqual(run.envelope["error"]["stage"], "package-resolution")


# --- coh-pkg-05: classifier + authenticated inventory + approval -------------

class TestCohPkg05Classifier(unittest.TestCase):
    def test_requirement_bearing_json_declared_informative_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()},
                         inventory=[{"path": "specs/a.json", "kind": "informative"}])
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("specs/a.json", str(ctx.exception))
            self.assertIn("informative", str(ctx.exception))

    def test_requirement_bearing_markdown_declared_informative_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            md = b"### Requirement: shipped truth\n\n#### Scenario: a\n"
            pkg = _mkpkg(Path(td) / "pkg", files={"docs/REQ.md": md},
                         inventory=[{"path": "docs/REQ.md", "kind": "informative"}])
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("docs/REQ.md", str(ctx.exception))

    def test_requirement_bearing_file_omitted_from_the_inventory_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={
                "specs/a.json": _adoc(),
                "specs/hidden.json": _adoc("hidden.requirement"),
            }, inventory=[{"path": "specs/a.json", "kind": "normative"}])
            with self.assertRaises(package.PackageError) as ctx:
                package.resolve(str(pkg))
            self.assertIn("specs/hidden.json", str(ctx.exception))
            self.assertIn("omitted", str(ctx.exception))

    def test_pure_commentary_outside_the_inventory_is_accepted(self):
        # Negative control: the classifier must not reject honest commentary.
        with tempfile.TemporaryDirectory() as td:
            pkg = _mkpkg(Path(td) / "pkg", files={"specs/a.json": _adoc()})
            (pkg / "COMMENTARY.md").write_text("informative note, synthetic\n",
                                               encoding="utf-8")
            self.assertIn("package_digest", package.resolve(str(pkg)))

    def test_the_full_service_rejects_a_hidden_requirement(self):
        with tempfile.TemporaryDirectory() as td:
            req_path, _out = _service_world(Path(td))
            pkg = Path(json.loads(req_path.read_text(encoding="utf-8"))
                       ["openspec"]["root"])
            (pkg / "specs" / "hidden.json").write_bytes(
                _adoc("hidden.requirement"))
            mp = pkg / "package.json"
            manifest = json.loads(mp.read_text(encoding="utf-8"))
            manifest["normative_inventory"].append(
                {"path": "specs/hidden.json", "kind": "informative",
                 "digest": _file_digest((pkg / "specs" / "hidden.json").read_bytes())})
            mp.write_text(json.dumps(manifest), encoding="utf-8")
            run = ServiceRun(req_path)
            self.assertEqual(run.returncode, 30, run.stderr)
            self.assertNotEqual(run.envelope["decision"], "PASS")
            reason = run.envelope["error"]["reason"]
            self.assertIn("specs/hidden.json", reason)
            self.assertIn("informative", reason)


if __name__ == "__main__":
    unittest.main()
