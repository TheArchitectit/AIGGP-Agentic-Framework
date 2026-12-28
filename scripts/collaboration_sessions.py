"""User/agent adapter for parent-claim work-session tracing (no spawning).

Kept separate from the human-facing command entry point so agents have one
small API surface for delegated work, while global PT claims remain separate.
"""

OPERATIONS = ("checkout", "status", "checkpoint", "heartbeat", "check-in", "release")


def add_arguments(sub, default_agent):
    for prefix in ("session", "agent"):
        for operation in OPERATIONS:
            name = prefix + "-" + operation
            p = sub.add_parser(name, help="trace delegated work; does not claim a PT or accept work")
            p.add_argument("unit", help="already claimed parent PT-nnnn")
            if operation == "status":
                p.add_argument("--worker")
                p.add_argument("--session")
                continue
            p.add_argument("--holder", default=default_agent, required=default_agent is None,
                           help="current PT holder (the delegating agent's audit label)")
            p.add_argument("--worker", required=True, help="child worker audit label")
            p.add_argument("--claim", help="parent claim delegated to this child checkout")
            p.add_argument("--operator")
            if operation == "checkout":
                p.add_argument("--tasks", nargs="+", help="TK IDs in the parent's scope")
            else:
                p.add_argument("--session", required=True)
            if operation in ("checkpoint", "check-in"):
                p.add_argument("--summary", required=True)
                p.add_argument("--evidence", nargs="+", default=[])
                p.add_argument("--commit", default="HEAD" if operation == "check-in" else None)
            if operation == "check-in":
                p.add_argument("--push", action="store_true", help="push and verify this work/ branch")
            if operation == "release":
                p.add_argument("--reason", required=True)


def run_session(args, operation, emit, read_json):
    """Invoke the raw session protocol or return a small, typed status view."""
    if operation == "session-status":
        state = read_json("slice_partitions.py", "status", args.unit, "--json")
        runs = [run for run in state.get("sessions", {}).values()
                if (not args.worker or run["worker"] == args.worker)
                and (not args.session or run["id"] == args.session)]
        runs.sort(key=lambda run: (run["since"], run["id"]))
        return emit(operation, 0, data={"unit": args.unit, "slice": state["slice"],
                                        "holder": state["holder"], "sessions": runs})
    extra = ["--agent", args.holder, "--worker", args.worker]
    for field in ("claim", "session", "summary", "commit", "reason", "operator"):
        value = getattr(args, field, None)
        if value:
            extra += ["--" + field, value]
    for field in ("tasks", "evidence"):
        values = getattr(args, field, None)
        if values:
            extra += ["--" + field, *values]
    if getattr(args, "push", False):
        extra.append("--push")
    result = read_json("slice_partitions.py", operation, args.unit, *extra)
    return emit(operation, 0, data={"session": result, "merged": False,
                                    "independently_accepted": False})
