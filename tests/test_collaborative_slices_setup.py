#!/usr/bin/env python3
"""Behavioral tests for the collaborative-slices setup generator.

Every test invokes the real CLI in a subprocess against a temporary root.
Nothing here inspects source text: the assertions read what the generator
actually wrote (or refused to write).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "collaborative_slices_setup.py"
DEMO = REPO / "templates" / "collaborative-slices"
FILES = ["registry.jsonl", "dispositions.jsonl", "task-map.jsonl",
         "requirement-tasks.jsonl", "partitions.jsonl", "requirement-map.md",
         "slice-scope.md"]
SPEC_TEXT = "# Spec\n\nA real spec body.\n"


def task(raw, text="Do the task.", section=None):
    row = {"id": raw, "text": text}
    if section is not None:
        row["section"] = section
    return row


def requirement(rid, refs, spec_path="specs/spec.md", title=None):
    row = {"id": rid, "spec_path": spec_path, "task_refs": refs}
    if title is not None:
        row["title"] = title
    return row


def package(change="change-a", alias="pkg-a", disposition="active",
            partitions=None, depends_on=None):
    row = {"change": change, "alias": alias, "disposition": disposition,
           "partitions": partitions or []}
    if depends_on is not None:
        row["depends_on"] = depends_on
    return row


def partition(title="part-one", tasks=None, reqs=None, **extra):
    row = {"title": title, "tasks": tasks or [task("t1")],
           "requirements": reqs or [requirement("r1", ["t1"])]}
    row.update(extra)
    return row


class SetupCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="slices-test-"))
        self.root = self.tmp / "repo"
        (self.root / "specs").mkdir(parents=True)
        (self.root / "specs" / "spec.md").write_text(SPEC_TEXT, encoding="utf-8")
        self.manifest_path = self.tmp / "manifest.json"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def manifest(self, packages, name="manifest.json"):
        path = self.tmp / name
        path.write_text(json.dumps({"schema": "devgate.collaboration/v1",
                                    "packages": packages}), encoding="utf-8")
        return path

    def run_cli(self, manifest, write=False):
        args = [sys.executable, str(SCRIPT), str(manifest), "--root", str(self.root)]
        if write:
            args.append("--write")
        return subprocess.run(args, capture_output=True, text=True, check=False)

    def write_ok(self, packages):
        manifest = self.manifest(packages)
        result = self.run_cli(manifest, write=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.root / "openspec" / "slices"

    def rows(self, target, name):
        return [json.loads(line) for line in
                (target / name).read_text(encoding="utf-8").splitlines() if line]


class TestDryRunAndDeterminism(SetupCase):
    def test_dry_run_reports_counts_and_writes_nothing(self):
        manifest = self.manifest([package(partitions=[
            partition(tasks=[task("t1"), task("t2")],
                      reqs=[requirement("r1", ["t1", "t2"])])])])
        result = self.run_cli(manifest)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DRY RUN (nothing written)", result.stdout)
        self.assertIn("registry.jsonl=1", result.stdout)
        self.assertIn("task-map.jsonl=2", result.stdout)
        self.assertFalse((self.root / "openspec").exists())

    def test_two_writes_are_byte_identical(self):
        packages = [package(partitions=[partition(tasks=[task("t1"), task("t2")],
                                                  reqs=[requirement("r1", ["t1", "t2"])])])]
        manifest = self.manifest(packages)
        outputs = []
        for name in ("one", "two"):
            root = self.tmp / name
            shutil.copytree(self.root, root)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(manifest), "--root", str(root), "--write"],
                capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            outputs.append({f: (root / "openspec" / "slices" / f).read_bytes() for f in FILES})
        self.assertEqual(outputs[0], outputs[1])

    def test_manifest_digest_ignores_manifest_path(self):
        packages = [package(partitions=[partition()])]
        first = self.manifest(packages, "first.json")
        second = self.manifest(packages, "second.json")
        digs = []
        for path in (first, second):
            out = self.run_cli(path).stdout
            digs.append(out.split("manifest_sha256: ")[1].splitlines()[0])
        self.assertEqual(digs[0], digs[1])


class TestHashesAndBindings(SetupCase):
    def test_spec_and_task_hashes_bind_real_bytes(self):
        text = "Ship the slice with a real body.\n"
        target = self.write_ok([package(partitions=[
            partition(tasks=[task("t1", text)], reqs=[requirement("r1", ["t1"])])])])
        req = self.rows(target, "requirement-tasks.jsonl")[0]
        mapped = self.rows(target, "task-map.jsonl")[0]
        self.assertEqual(req["spec_sha256"], hashlib.sha256(SPEC_TEXT.encode()).hexdigest())
        self.assertEqual(mapped["text_sha256"], hashlib.sha256(text.encode()).hexdigest())
        self.assertEqual(req["binding"], "manifest")
        self.assertTrue(req["resolved"])
        self.assertEqual(req["sources"], {"t1": "setup-manifest"})
        self.assertEqual(req["tasks"], [mapped["tk"]])
        self.assertEqual(req["requirement"], "change-a:r1")

    def test_allocation_is_global_in_manifest_order(self):
        packages = [
            package("a", "alias-a", partitions=[partition("p", [task("t")],
                                                          [requirement("r", ["t"])])]),
            package("b", "alias-b", partitions=[partition("q", [task("t")],
                                                          [requirement("r", ["t"])])]),
        ]
        target = self.write_ok(packages)
        self.assertEqual([r["id"] for r in self.rows(target, "registry.jsonl")],
                         ["SL-0001", "SL-0002"])
        self.assertEqual([r["id"] for r in self.rows(target, "partitions.jsonl")],
                         ["PT-0001", "PT-0002"])
        self.assertEqual([r["tk"] for r in self.rows(target, "task-map.jsonl")],
                         ["TK-0001", "TK-0002"])
        self.assertEqual([r["requirement"] for r in self.rows(target, "requirement-tasks.jsonl")],
                         ["a:r", "b:r"])


class TestValidationRefusals(SetupCase):
    def assert_refused(self, packages, needle):
        result = self.run_cli(self.manifest(packages), write=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(needle, result.stderr)
        self.assertFalse((self.root / "openspec").exists())

    def test_partition_path_scope_round_trip(self):
        part = partition(write_paths=['src/model/'], shared_paths=['CHECKSUMS.sha256'])
        target = self.write_ok([package(partitions=[part])])
        record, = self.rows(target, 'partitions.jsonl')
        for key in ('write_paths', 'shared_paths'):
            self.assertEqual(record[key], part[key])

    def test_partition_paths_must_be_repo_relative(self):
        for path in ('../escape', '/absolute', 'src//', '.', 'src/*'):
            with self.subTest(path=path):
                self.assert_refused([package(partitions=[partition(write_paths=[path])])],
                                    'invalid scope path')

    def test_same_bare_id_in_two_packages_is_allowed(self):
        target = self.write_ok([
            package("a", "alias-a", partitions=[partition()]),
            package("b", "alias-b", partitions=[partition()]),
        ])
        self.assertEqual(len(self.rows(target, "requirement-tasks.jsonl")), 2)

    def test_duplicate_canonical_requirement_owner_fails(self):
        self.assert_refused([
            package(partitions=[
                partition("one", [task("t1")], [requirement("r1", ["t1"])]),
                partition("two", [task("t2")], [requirement("r1", ["t2"])]),
            ]),
            package(alias="pkg-b", partitions=[partition("three")]),
        ], "duplicate canonical requirement 'change-a:r1'")

    def test_duplicate_task_id_within_package_fails(self):
        self.assert_refused([package(partitions=[partition(tasks=[task("t1"), task("t1")])])],
                            "duplicate task id t1")

    def test_duplicate_task_refs_fail(self):
        self.assert_refused([package(partitions=[partition(
            tasks=[task("t1")], reqs=[requirement("r1", ["t1", "t1"])])])],
            "duplicate task ref 't1'")

    def test_unknown_task_ref_fails(self):
        """collab-scope-01 rejects a misspelled task reference with its identity."""
        self.assert_refused([package(partitions=[partition(
            tasks=[task("t1")], reqs=[requirement("r1", ["t9"])])])],
            "unknown task ref 't9'")

    def test_missing_owner_refs_fail(self):
        self.assert_refused([package(partitions=[partition(
            tasks=[task("t1")], reqs=[requirement("r1", [])])])],
            "task_refs")

    def test_missing_spec_file_fails(self):
        self.assert_refused([package(partitions=[partition(
            reqs=[requirement("r1", ["t1"], spec_path="specs/absent.md")])])],
            "spec file not found")

    def test_path_traversal_and_absolute_paths_fail(self):
        for spec_path in ("../outside.md", "/etc/hostname"):
            with self.subTest(spec_path=spec_path):
                result = self.run_cli(self.manifest([package(partitions=[partition(
                    reqs=[requirement("r1", ["t1"], spec_path=spec_path)])])]), write=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse((self.root / "openspec").exists())

    def test_symlink_escape_fails(self):
        outside = self.tmp / "outside.md"
        outside.write_text("secret\n", encoding="utf-8")
        os.symlink(outside, self.root / "specs" / "link.md")
        result = self.run_cli(self.manifest([package(partitions=[partition(
            reqs=[requirement("r1", ["t1"], spec_path="specs/link.md")])])]), write=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("escapes the repository root", result.stderr)

    def test_existing_target_is_preserved(self):
        target = self.root / "openspec" / "slices"
        target.mkdir(parents=True)
        sentinel = target / "registry.jsonl"
        sentinel.write_text("prior\n", encoding="utf-8")
        result = self.run_cli(self.manifest([package(partitions=[partition()])]), write=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("refusing to overwrite", result.stderr)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "prior\n")

    def test_package_dependency_cycle_fails(self):
        self.assert_refused([
            package("a", "alias-a", depends_on=["alias-b"], partitions=[partition()]),
            package("b", "alias-b", depends_on=["alias-a"], partitions=[partition()]),
        ], "package dependency cycle")

    def test_partition_declared_cycle_fails(self):
        self.assert_refused([package(partitions=[
            partition("one", tasks=[task("t1")], reqs=[requirement("r-one", ["t1"])],
                      depends_on=["two"]),
            partition("two", tasks=[task("t2")], reqs=[requirement("r-two", ["t2"])],
                      depends_on=["one"]),
        ])], "partition dependency cycle")


class TestDependenciesAndDemo(SetupCase):
    def test_declared_and_derived_dependencies_are_recorded(self):
        packages = [package(partitions=[
            partition("core", [task("a")], [requirement("r1", ["a"])]),
            partition("report", [task("b")], [requirement("r2", ["a", "b"])],
                      depends_on=["core"]),
        ])]
        target = self.write_ok(packages)
        parts = self.rows(target, "partitions.jsonl")
        self.assertEqual(parts[0]["depends_on"], [])
        self.assertEqual(parts[1]["depends_on"], [parts[0]["id"]])
        self.assertNotIn("derived_depends_on", parts[1])
        self.assertEqual(self.rows(target, "registry.jsonl")[0]["id"], "SL-0001")
        self.assertTrue(parts[1]["requirements"][0].startswith("change-a:"))

    def test_two_claimable_partitions_in_one_stage_from_demo(self):
        demo = self.tmp / "demo"
        shutil.copytree(DEMO / "demo", demo)
        manifest = DEMO / "manifest.example.json"
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(manifest), "--root", str(demo), "--write"],
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        target = demo / "openspec" / "slices"
        parts = self.rows(target, "partitions.jsonl")
        active = [p for p in parts if p["slice"] == "SL-0001"]
        self.assertEqual(len(active), 2)
        owned = [tuple(p["requirements"]) for p in active]
        self.assertEqual(len(set(owned[0]) & set(owned[1])), 0)
        self.assertEqual(len(set(active[0]["tasks"]) & set(active[1]["tasks"])), 0)
        planning = self.rows(target, "dispositions.jsonl")[1]
        parent = self.rows(target, "registry.jsonl")[1]
        self.assertEqual(planning["disposition"], "planning-only")
        self.assertEqual(parent["depends_on"], ["SL-0001"])
        self.assertIn("BLOCKER-PARTITION-PLANNING-ONLY", parent["blocked_on"])

    def test_markdown_views_have_no_trailing_spaces_or_claims(self):
        target = self.write_ok([package(partitions=[partition()])])
        for name in ("requirement-map.md", "slice-scope.md"):
            text = (target / name).read_text(encoding="utf-8")
            for line in text.splitlines():
                self.assertEqual(line, line.rstrip(), f"trailing space in {name}")
            self.assertNotIn("PASS", text)
            self.assertIn("not acceptance evidence", text)


if __name__ == "__main__":
    unittest.main()
