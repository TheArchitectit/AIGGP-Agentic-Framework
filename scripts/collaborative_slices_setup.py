#!/usr/bin/env python3
"""Validate a data-only manifest and initialize collaborative slice metadata.

Usage: collaborative_slices_setup.py MANIFEST --root PATH [--write]
The default validates and writes nothing. --write creates a NEW
<root>/openspec/slices directory and never overwrites an existing target.
Bindings and dispositions are not acceptance evidence or execution authorization.
"""
# spec: collab-scope-01
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path, PurePosixPath

from collaborative_slices_render import FILES, render

SCHEMA = "devgate.collaboration/v1"
DISPOSITIONS = {"active", "planning-only", "documentation-workstream",
                "labeled-history", "record-only"}


class SetupError(Exception):
    pass


def need(condition, message):
    if not condition:
        raise SetupError(message)


def text(value, where, optional=False):
    if optional and value is None:
        return None
    need(isinstance(value, str) and value.strip(), "%s: nonempty string required" % where)
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise SetupError("%s: valid UTF-8 required" % where) from exc
    return value


def obj(value, where):
    need(isinstance(value, dict), "%s: object required" % where)
    return value


def items(value, where, empty=False):
    need(isinstance(value, list) and (empty or bool(value)), "%s: nonempty list required" % where)
    return value


def allowed(mapping, names, where):
    unknown = set(mapping) - set(names)
    need(not unknown, "%s: unknown fields %s" % (where, sorted(unknown)))


def named(value, where):
    value = text(value, where)
    need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value) is not None,
         "%s: use 1-128 safe id characters" % where)
    return value


def strings(value, where, empty=True):
    return [text(v, where) for v in items(value, where, empty=empty)]


def canonical_digest(manifest):
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def spec_bytes(root, path, where):
    text(path, where)
    relative = PurePosixPath(path)
    need(not relative.is_absolute() and "\\" not in path and ".." not in relative.parts and
         not re.match(r"^[A-Za-z]:", path), "%s: use a contained repo-relative POSIX path" % where)
    try:
        source = (root / relative).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise SetupError("%s: spec file not found: %s (%s)" % (where, path, exc)) from exc
    try:
        source.relative_to(root)
    except ValueError as exc:
        raise SetupError("%s: spec_path escapes the repository root: %s" % (where, path)) from exc
    need(source.is_file(), "%s: spec must be a regular file" % where)
    return source.read_bytes()


def next_id(counters, kind, prefix):
    value = counters[kind]
    need(value <= 9999, "%s: four-digit identity limit reached" % prefix)
    counters[kind] += 1
    return "%s-%04d" % (prefix, value)


def check_cycles(nodes, edges, kind):
    done = set()
    for node in nodes:
        if node in done:
            continue
        stack = [(node, iter(sorted(edges[node])))]
        active, trail = {node}, [node]
        while stack:
            current, choices = stack[-1]
            dependency = next(choices, None)
            if dependency is None:
                done.add(current)
                active.discard(current)
                trail.pop()
                stack.pop()
            elif dependency in active:
                raise SetupError("%s dependency cycle: %s" % (kind, " -> ".join(trail + [dependency])))
            elif dependency not in done:
                need(dependency in edges, "unknown dependency %s" % dependency)
                active.add(dependency)
                trail.append(dependency)
                stack.append((dependency, iter(sorted(edges[dependency]))))


def load_manifest(path, root):
    try:
        manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise SetupError("cannot read manifest as UTF-8 JSON: %s" % exc) from exc
    obj(manifest, "manifest")
    allowed(manifest, ("schema", "packages"), "manifest")
    need(manifest.get("schema") == SCHEMA, "manifest schema must be %s" % SCHEMA)
    counters = {"slice": 1, "part": 1, "task": 1}
    packages, aliases, changes, requirements = [], {}, set(), set()
    for index, source in enumerate(items(manifest.get("packages"), "packages")):
        where = "packages[%d]" % index
        obj(source, where)
        allowed(source, ("change", "alias", "integration", "disposition", "depends_on", "partitions"), where)
        change, alias = named(source.get("change"), where + ".change"), named(source.get("alias"), where + ".alias")
        need(change not in changes and alias not in aliases, "%s: change and alias must be unique" % where)
        changes.add(change)
        disposition = text(source.get("disposition"), where + ".disposition")
        need(disposition in DISPOSITIONS, "%s: unknown disposition %r" % (where, disposition))
        integration = text(source.get("integration", "main"), where + ".integration")
        need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", integration) is not None, where + ".integration: invalid branch")
        parent = next_id(counters, "slice", "SL")
        aliases[alias] = parent
        tasks, partitions, blockers = {}, [], []
        titles = set()
        for p_index, part in enumerate(items(source.get("partitions"), where + ".partitions")):
            pw = "%s.partitions[%d]" % (where, p_index)
            obj(part, pw)
            # spec: collab-paths-01
            allowed(part, ("title", "depends_on", "blocked_on", "requirements", "tasks",
                           "write_paths", "shared_paths"), pw)
            if "shared_paths" in part or "write_paths" in part:
                for key in ("write_paths", "shared_paths"):
                    for path in strings(part.get(key, []), pw + "." + key, empty=key == "shared_paths"):
                        need(re.fullmatch(r"[A-Za-z0-9_./-]+", path) and
                             all(piece not in ("", ".", "..") for piece in path.removesuffix("/").split("/")),
                             "%s: invalid scope path %r" % (pw, path))
            title = text(part.get("title"), pw + ".title")
            need(title not in titles, "%s: duplicate partition title" % pw)
            titles.add(title)
            declared = {r: [] for r in ("depends_on", "blocked_on")}
            for key in declared:
                declared[key] = strings(part.get(key, []), pw + "." + key)
            mappings = {"id": next_id(counters, "part", "PT"), "title": title,
                        "declared_deps": declared["depends_on"], "blocked_on": declared["blocked_on"],
                        "tasks": [], "requirements": [], "derived": set()}
            for key in ("write_paths", "shared_paths"):
                if key in part:
                    mappings[key] = part[key]
            for t_index, task in enumerate(items(part.get("tasks"), pw + ".tasks")):
                tw = "%s.tasks[%d]" % (pw, t_index)
                obj(task, tw)
                allowed(task, ("id", "section", "text", "checked"), tw)
                raw = named(task.get("id"), tw + ".id")
                need(raw not in tasks, "%s: duplicate task id %s" % (pw, raw))
                body = text(task.get("text"), tw + ".text")
                row = {"tk": next_id(counters, "task", "TK"), "raw": raw, "change": change,
                       "task": raw, "section": text(task.get("section"), tw + ".section", True),
                       "text_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                       "checked": task.get("checked", False), "summary": " ".join(body.split())[:100].rstrip()}
                need(isinstance(row["checked"], bool), "%s.checked: boolean required" % tw)
                tasks[raw] = title
                mappings["tasks"].append(row)
            for r_index, req in enumerate(items(part.get("requirements"), pw + ".requirements", empty=True)):
                rw = "%s.requirements[%d]" % (pw, r_index)
                obj(req, rw)
                allowed(req, ("id", "title", "spec_path", "task_refs"), rw)
                rid = named(req.get("id"), rw + ".id")
                canonical = "%s:%s" % (change, rid)
                need(canonical not in requirements, "%s: duplicate canonical requirement %r" % (rw, canonical))
                requirements.add(canonical)
                refs = strings(req.get("task_refs"), rw + ".task_refs", empty=False)
                repeated = sorted({ref for ref in refs if refs.count(ref) > 1})
                need(not repeated, "%s: duplicate task ref %r" % (rw, repeated[0] if repeated else None))
                missing = sorted(set(refs) - set(tasks))
                need(not missing, "%s: unknown task ref %r" % (rw, missing[0] if missing else None))
                for ref in refs:
                    if tasks[ref] != title:
                        mappings["derived"].add(tasks[ref])
                source_path = spec_bytes(root, req.get("spec_path"), rw + ".spec_path")
                mappings["requirements"].append({"requirement": canonical, "reqid": rid,
                    "change": change, "title": text(req.get("title"), rw + ".title", True) or rid,
                    "spec_path": req.get("spec_path"), "spec_sha256": hashlib.sha256(source_path).hexdigest(),
                    "task_refs": refs, "binding_complete": not bool(mappings["blocked_on"] or disposition != "active")})
            partitions.append(mappings)
        packages.append({"change": change, "alias": alias, "id": parent, "disposition": disposition,
                         "integration": integration, "depends_raw": strings(source.get("depends_on", []), where + ".depends_on"),
                         "partitions": partitions})
    check_cycles(aliases, {p["alias"]: p["depends_raw"] for p in packages}, "package")
    edges = {}
    for package in packages:
        titles = {part["title"]: part["id"] for part in package["partitions"]}
        for part in package["partitions"]:
            names = set(part["declared_deps"]) | part["derived"]
            need(names <= set(titles), "%s: unknown declared partition dependency" % part["title"])
            edges[part["id"]] = sorted({titles[name] for name in names})
    check_cycles(list(edges), edges, "partition")
    return manifest, packages, aliases


def make_rows(manifest, packages, aliases):
    registry, dispositions, task_map, bindings, partitions = [], [], [], [], []
    digest = canonical_digest(manifest)
    for package in packages:
        parent = {"id": package["id"], "alias": package["alias"], "change": package["change"],
                  "depends_on": [aliases[dep] for dep in package["depends_raw"]],
                  "integration": package["integration"], "disposition": package["disposition"],
                  "manifest_sha256": digest}
        if package["disposition"] == "planning-only":
            parent["blocked_on"] = ["BLOCKER-PARTITION-PLANNING-ONLY"]
        elif package["disposition"] != "active":
            parent["baseline"] = {"state": "record-only", "note": "non-executable package disposition"}
        registry.append(parent)
        dispositions.append({"slice": package["id"], "change": package["change"],
                             "disposition": package["disposition"],
                             "note": "manifest-declared execution disposition, not execution approval"})
        titles = {p["title"]: p["id"] for p in package["partitions"]}
        all_tasks = {task["raw"]: task["tk"] for part in package["partitions"] for task in part["tasks"]}
        for part in package["partitions"]:
            pt = part["id"]
            for task in part["tasks"]:
                task = dict(task)
                task.pop("raw")
                task_map.append(task)
            for req in part["requirements"]:
                bindings.append({key: value for key, value in req.items() if key != "task_refs"} |
                                 {"tasks": [all_tasks[ref] for ref in req["task_refs"]],
                                  "resolved": True, "binding": "manifest",
                                  "sources": {ref: "setup-manifest" for ref in req["task_refs"]},
                                  "partition": pt, "slice": package["id"]})
            partitions.append({"id": pt, "slice": package["id"], "change": package["change"],
                               "requirements": [r["requirement"] for r in part["requirements"]],
                               "tasks": [t["tk"] for t in part["tasks"]],
                               "depends_on": sorted({titles[d] for d in part["declared_deps"] + list(part["derived"])}),
                               "blocked_on": part["blocked_on"], "title": part["title"],
                               **{k: part[k] for k in ("write_paths", "shared_paths") if k in part}})
    return {"registry.jsonl": registry, "dispositions.jsonl": dispositions,
            "task-map.jsonl": task_map, "requirement-tasks.jsonl": bindings,
            "partitions.jsonl": partitions, "manifest_sha256": digest}


def write_target(target, files):
    need(not target.exists(), "refusing to overwrite existing target")
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".collaborative-slices-", dir=target.parent))
    try:
        for name in FILES:
            (staging / name).write_text(files[name], encoding="utf-8", newline="\n")
        os.rename(staging, target)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("--root", required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    try:
        root = Path(args.root).resolve()
        need(root.is_dir(), "project root must be a directory")
        manifest, packages, aliases = load_manifest(args.manifest, root)
        rows = make_rows(manifest, packages, aliases)
        target = root / "openspec" / "slices"
        if args.write:
            write_target(target, render(rows))
            print("collaborative-slices setup: wrote %d files to %s" % (len(FILES), target))
        else:
            print("collaborative-slices setup: DRY RUN (nothing written)")
        print("manifest_sha256: %s" % rows["manifest_sha256"])
        print("rows: " + " ".join("%s=%d" % (name, len(rows[name])) for name in FILES[:5]))
        print("target: %s" % target)
        return 0
    except SetupError as exc:
        print("collaborative-slices setup: error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
