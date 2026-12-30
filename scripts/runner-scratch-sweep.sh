#!/bin/sh
# POSIX shell entrypoint for the scratch sweep. The GitHub Actions runner only
# accepts hook scripts whose names end in .sh, .ps1 or .js, so the .py tool
# cannot be the hook path directly (measured 2026-12-30: "##[error]...py is not
# a valid path to a script"). This launcher delegates to it.
exec python3 "$(dirname "$0")/runner-scratch-sweep.py" "$@"
