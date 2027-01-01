# GPU hybrid development workflow

**Requirement:** gpu-hybrid-workflow / gpu-hybrid-loop-01, gpu-hybrid-record-02,
gpu-hybrid-gates-03, gpu-hybrid-structure-04, gpu-hybrid-second-host-05

The hybrid workflow is one loop with five rules. It exists because GPU work
fails in two opposite ways: a loop that stays live on the device but leaves no
record no reviewer can follow, and a record that is clean but was never
re-checked against real hardware. The loop keeps both true at once.

## The loop

```text
        host A (the loop host)                    the work branch
  +--------------------------------+        +-------------------------+
  | run -> read -> fix -> run ...  | --+    | pushed every converged  |
  +--------------------------------+   |    | step; gates run on each |
              ^            |            +--> | push in parallel        |
              |            v            |    +-------------------------+
              +--- converged step ------+              |
                                                       v
                                          gates clean at final SHA
                                                       |
                                          +------------+-----------+
                                          | re-run the device      |
                                          | battery on host B at   |
                                          | the exact landed SHA   |
                                          +------------------------+
```

1. **Live loop on one GPU host** (gpu-hybrid-loop-01). Iterate the device path
   on exactly one loop host. Every attempt is a recorded run: the invocation,
   the revision, and what it produced. A run that produced nothing is `NOT_RUN`
   with its blocker named — an artifact the host lacks, a window that is not
   open, a capability it does not have. The record says so; the loop moves to
   work the host can execute. Never two hosts iterating at once: a fix that
   moved under two live loops is a run neither host can replay.

2. **Record every converged step, immediately** (gpu-hybrid-record-02). When a
   run produces the behavior the step aimed for, that step is committed and
   pushed on the spot. The pushed branch is the record — work that exists only
   on the device machine is not evidence. A fix's message is written only after
   the fix was verified on disk; the message names what was read back. Each
   commit names the run that verified it.

3. **Gates run in parallel, on every push** (gpu-hybrid-gates-03). The project's
   gate suite runs against each pushed step while the loop keeps iterating.
   Totals are recorded as measured, not as green. Before advancing a revision,
   the gate verdict must name that exact pushed SHA; a green run on a superseded
   SHA never stands for the current code. A red gate row is named with its owner
   at that revision: the loop either pays it in a later step or leaves it
   named. No row is dropped, waived, or retried into green.

4. **Structure holds during the loop** (gpu-hybrid-structure-04). File layout,
   module boundaries, naming and cross-module naming rules hold at every
   pushed step — the loop never defers structure to the end. When a step adds
   or reshapes a module, the split is named in the commit. Code that serves
   more than one model or target carries no single-target facts; the facts
   stay in the single-target units the project's naming rules define. A record
   whose structure arrives at the end is a record no review can follow.

5. **Second-host re-execution at the landed SHA** (gpu-hybrid-second-host-05).
   When the gate suite is clean at the final revision, the device battery
   re-runs on a second GPU host at that exact revision. The second-host run is
   the independent cell confirmation: both hosts' rows are recorded at the
   landed SHA, and a result measured on one host never crosses to the other.
   If the two hosts disagree, the difference is recorded as a finding at that
   revision — never averaged, never generalized.

## Why a second host, and why at the landed SHA

A device result is a property of a cell: driver, memory, clocks, and the
artifact as that host holds it. One host proves that host. The second-host
re-run is what turns "it works on the loop box" into "the landed code runs on
two independent cells" — and because it runs at the exact landed SHA, the
confirmation belongs to the code that shipped, not to an earlier iteration.

## What this workflow is not

- It is not a qualification. P5-class qualification rows, their controls and
  their windows stay under the consuming project's own qualification rules.
- It is not a substitute for the gate suite. The second-host run confirms the
  device leg; the gates own the rest.
- It is not permission for unattended device work. Runs are supervised; a
  window that is not open stays `NOT_RUN`.

## Consumer wiring

A GPU project adopting this workflow names, in its own tracked procedure:

- the **loop host** and the **confirmation host** (by policy label, never by
  hardware identity in the public tree);
- its **run record** shape (the invocation, revision, result and blocker rows
  this workflow requires);
- its **gate suite** invocation and where the parallel verdicts are recorded;
- its **structural rules** referenced by gpu-hybrid-structure-04.

The five requirement ids above are the audit surface: a consumer's evidence
records name the ids they satisfy.
