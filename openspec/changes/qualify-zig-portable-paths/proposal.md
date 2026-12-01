# Make scene-inventory paths portable and lossless

## Why

Scene-inventory reports are consumed as repository-relative paths. Converting
every backslash in a rendered string to `/` makes Windows output look portable,
but corrupts a valid Linux filename whose name contains a literal backslash.

## What changes

- Define stable report paths as `Path.relative_to(root).as_posix()`.
- Keep native `Path` objects for all filesystem access.
- Add positive Windows-compatible behavior tests and a Linux-only regression
  fixture for a literal backslash filename.

This change is limited to report representation and does not change discovery,
scope, engine selection, or file contents.
