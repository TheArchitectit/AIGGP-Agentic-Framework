# Sprint plan — portable scene-inventory paths

This change extends the [`zig-opengl-engine` capability sprint](../../../sprints/capabilities/zig-opengl-engine.md)
with a report-boundary portability control. The framework tooling maintainer
owns the implementation; the independent auditor replays Windows and Linux
fixtures; the consuming game owner remains responsible for any game-specific
confirmation.

## Evidence sequence

1. Replay the source and focused tests on the reviewed commit.
2. Run the Linux literal-backslash fixture and confirm the emitted path is
   lossless and slash-stable.
3. Run strict OpenSpec and traceability on the candidate.
4. Archive only after independent review; no DG02 state promotion is implied.
