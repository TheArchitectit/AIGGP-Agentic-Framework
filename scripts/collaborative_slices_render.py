"""Render validated collaborative-slice rows; no spec parsing or completion claims."""
# spec: collab-scope-01
import json

FILES = ("registry.jsonl", "dispositions.jsonl", "task-map.jsonl",
         "requirement-tasks.jsonl", "partitions.jsonl", "requirement-map.md",
         "slice-scope.md")


def _cell(value):
    return " ".join(str(value).split()).replace("|", "/")


def render(rows):
    files = {name: "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows[name])
             for name in FILES[:5]}
    lines = ["# Requirement -> partition map", "",
             "Generated from an explicit manifest. Scope is not acceptance evidence,",
             "completion or execution authorization. Task and spec hashes bind sources.",
             "", "| Canonical requirement | Slice | Partition | Title | Spec |",
             "| --- | --- | --- | --- | --- |"]
    for row in rows["requirement-tasks.jsonl"]:
        lines.append("| %s | %s | %s | %s | %s |" % (
            _cell(row["requirement"]), row["slice"], row["partition"],
            _cell(row["title"]), _cell(row["spec_path"])))
    files["requirement-map.md"] = "\n".join(lines + [""])
    parents = {row["id"]: row for row in rows["registry.jsonl"]}
    lines = ["# Slice and partition scope", "",
             "Generated from an explicit manifest. Non-active dispositions are not runnable.",
             "Dependencies use actual SL/PT ids. Ownership is not acceptance evidence,",
             "completion or authorization. See requirement-tasks.jsonl for source hashes.",
             ""]
    for part in rows["partitions.jsonl"]:
        parent = parents[part["slice"]]
        lines.extend(["## %s (%s) — %s" % (part["slice"], parent["alias"], part["change"]), "",
                      "- **Disposition:** %s" % parent["disposition"],
                      "- **Partition:** %s — %s" % (part["id"], _cell(part["title"])),
                      "- **Requirements:** %s" % (", ".join(part["requirements"]) or "none"),
                      "- **Depends on:** %s" % (", ".join(part["depends_on"]) or "none"),
                      "- **Blocked on:** %s" % (", ".join(part["blocked_on"]) or "none")])
        if "write_paths" in part:
            lines.append("- **Exclusive paths:** " + ", ".join(part["write_paths"]))
            lines.append("- **Shared paths:** " + (", ".join(part.get("shared_paths", [])) or "none"))
        for task in rows["task-map.jsonl"]:
            if task["tk"] in part["tasks"]:
                lines.append("  - %s: %s" % (task["tk"], _cell(task["summary"])))
        lines.append("")
    files["slice-scope.md"] = "\n".join(lines)
    return files
