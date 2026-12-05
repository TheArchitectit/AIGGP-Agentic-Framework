#!/usr/bin/env bash
# // spec: rel-upload-01
#
# scripts/publish_pypi.sh <project_root> <new_version> — the PyPI publish leg
# of scripts/deploy.sh (split out for DevGate's own file-size gate).
#
# rel-upload-01 (reconciled with the publish contract): a successful upload is
# attempted EXACTLY ONCE and a failed upload ABORTS the pipeline. The old H7
# shape — `if ! twine upload; then build; twine upload; fi` — retried after a
# FAILED upload, which the contract forbids: a failed attempt may already have
# published bytes (partial or unknown remote outcome) and a second upload of
# the same artifacts is exactly what "exactly once" rules out. Reversible
# preparation (building THIS version's artifacts) therefore happens BEFORE the
# one immutable upload, never after a failure. The client cannot prove the
# remote state after a failed upload; the abort message says so and claims
# nothing.
#
# Exit codes: non-zero on any failure (set -euo pipefail).

set -euo pipefail

PROJECT_ROOT="$1"
NEW_VERSION="$2"

cd "$PROJECT_ROOT"

shopt -s nullglob
ARTIFACTS=(dist/*-"$NEW_VERSION"*)
shopt -u nullglob

if [ "${#ARTIFACTS[@]}" -eq 0 ]; then
	echo "[deploy] no dist artifacts for v$NEW_VERSION — building sdist/wheel before the upload"
	python3 -m build || {
		echo "[deploy] ERROR: build failed — aborting BEFORE any upload (nothing was published)." >&2
		exit 1
	}
	shopt -s nullglob
	ARTIFACTS=(dist/*-"$NEW_VERSION"*)
	shopt -u nullglob
	if [ "${#ARTIFACTS[@]}" -eq 0 ]; then
		echo "[deploy] ERROR: build produced no dist artifacts matching *-$NEW_VERSION* — aborting before any upload." >&2
		exit 1
	fi
fi

if ! python3 -m twine upload "${ARTIFACTS[@]}" 2>&1; then
	echo "[deploy] ERROR: twine upload failed — aborting the pipeline." >&2
	echo "[deploy] ERROR: the registry may hold some, all, or none of the attempted artifacts; a failed upload's remote outcome is UNKNOWN to this client and is never claimed clean. Verify the registry state before any manual retry." >&2
	exit 1
fi
