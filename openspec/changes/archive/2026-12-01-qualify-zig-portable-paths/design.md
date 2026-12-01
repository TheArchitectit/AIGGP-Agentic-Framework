# Design

The report boundary is the only normalization boundary. `Path.as_posix()`
converts platform separators introduced by `Path.relative_to` while preserving
characters that are part of a filename. A Linux filename containing `\` is
therefore emitted with that character intact; a Windows path separator is
rendered as `/`. No string replacement is applied to native paths before an
open/read operation.

The Linux-only test is skipped on Windows because Windows cannot create a
filename containing `\`. CI on Linux executes it as a real filesystem fixture.
