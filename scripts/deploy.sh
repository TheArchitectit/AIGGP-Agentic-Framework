#!/usr/bin/env bash
# // spec: rel-upload-01, rel-artifact-01, rel-target-01, doc-version-01
#
# scripts/deploy.sh — Generic gated publish pipeline (language-agnostic).
#
# Auto-detects npm/cargo/pip and runs the matching build/test/publish commands;
# assumes no specific language or framework.
#
# Steps:
#   1. Clean git tree
#   2. Full gate (build + test + lint + regression + guardrails)
#   3. Schema health validation (if database configured)
#   4. Build artifacts (if applicable)
#   5. Version bump — package manifest AND the version-truth artifacts
#      (VERSION + CHANGELOG.md fold) in one step (doc-version-01), with a
#      tag ⇄ VERSION ⇄ CHANGELOG agreement check before anything publishes
#   6. Commit + tag + push (before publish — push failure aborts, stderr shown)
#   6b. Tag-reached-remote verification (--follow-tags pushes annotated tags only)
#   6c. ARTIFACT VERIFY (manifest-driven; skipped when unconfigured)
#   7. Publish (auto-detected: npm / cargo / pip / custom)
#   8. GitHub release
#
# Usage: ./scripts/deploy.sh <new-version>
#
# Optional: create .guardrails/release-artifact-contract.json (see
# release-artifact-contract.example.json) to assert the packed artifact really
# contains the files it must before an immutable publish. Absent = stage skipped.
#
# Exit codes: non-zero on any failure (set -euo pipefail).

set -euo pipefail

if [[ $# -ne 1 ]]; then
	echo "usage: $0 <new-version>" >&2
	echo "  e.g. $0 1.0.0" >&2
	exit 2
fi

NEW_VERSION="$1"
NEW_VERSION="${NEW_VERSION#v}"

if ! [[ "$NEW_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][0-9A-Za-z.-]+)?$ ]]; then
	echo "[deploy] ERROR: '$NEW_VERSION' is not a valid semver." >&2
	exit 2
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Layout detection (fix-vacuous-and-broken-gates, QA C7): the old line
# unconditionally assumed the submodule layout, so a standalone DevGate clone
# resolved PROJECT_ROOT to the repo's PARENT and the clean-tree gate aborted
# claiming unstaged changes (git diff on a non-repo exits 128). Same contract
# as detect-host-ci.py and guardrails-scan.mjs.
if [[ "$(basename "$ROOT")" == ".devgate" ]]; then
	PROJECT_ROOT="$(cd "$ROOT/.." && pwd)"
else
	PROJECT_ROOT="$ROOT"
fi
cd "$PROJECT_ROOT"

echo "[deploy] DevGate publish pipeline → v$NEW_VERSION"
echo "[deploy] DevGate dir: $ROOT"
echo "[deploy] Project dir: $PROJECT_ROOT"

# --- 1. clean git tree --------------------------------------------------------
# rel-target-01: the clean-tree check evaluates the PROJECT's own tree and
# diff — never the DevGate submodule's state. Submodule CONTENT dirt
# (--ignore-submodules=dirty) is the submodule's business; a moved submodule
# pointer is still a project change and still blocks.
if ! git -C "$PROJECT_ROOT" diff --quiet --ignore-submodules=dirty; then
	echo "[deploy] ERROR: working tree has unstaged changes." >&2
	git -C "$PROJECT_ROOT" diff --stat >&2 || true
	exit 1
fi
if ! git -C "$PROJECT_ROOT" diff --cached --quiet --ignore-submodules=dirty; then
	echo "[deploy] ERROR: index has staged but uncommitted changes." >&2
	exit 1
fi
# Untracked files were previously invisible to the clean-tree gate — the
# release commit's `git add -A` then swept in whatever happened to be lying
# around (build droppings, scratch notes) into an immutable tagged release.
UNTRACKED="$(git -C "$PROJECT_ROOT" ls-files --others --exclude-standard | head -5)"
if [ -n "$UNTRACKED" ]; then
	echo "[deploy] ERROR: untracked files present (would be swept into the release commit by git add -A):" >&2
	printf '%s\n' "$UNTRACKED" >&2
	echo "[deploy] commit, add to .gitignore, or remove them." >&2
	exit 1
fi
echo "[deploy] git tree clean."

# --- 2. full gate -------------------------------------------------------------
echo "[deploy] running gate: regression + guardrails"

# Run regression check. Script-location anchoring (QA C7 fix) resolves the
# PROJECT tree — the same tree guardrails-scan below evaluates. A release must
# gate the code being published, not the gate framework itself.
python3 "$ROOT/scripts/regression_check.py" --all --pre-commit || {
	echo "[deploy] FAIL: regression check failed — aborting deploy"
	exit 1
}

# Run guardrails scan
node "$ROOT/scripts/guardrails-scan.mjs" || {
	echo "[deploy] FAIL: guardrails scan failed — aborting deploy"
	exit 1
}

# Run project's own build/test/lint (whatever exists)
# Package-manager detection is the shared table (gate_common.detect_package_manager)
# so this deploy path cannot drift from regression_audit's view of the project.
cd "$PROJECT_ROOT"
PKG_MANAGER="$(python3 -c "import sys; sys.path.insert(0, '$ROOT/scripts'); import gate_common; print(gate_common.detect_package_manager('.') or '')")"
case "$PKG_MANAGER" in
	npm)
		echo "[deploy] detected npm project — running npm scripts"
		npm run build || { echo "[deploy] FAIL: npm build failed"; exit 1; }
		npm test || { echo "[deploy] FAIL: npm test failed"; exit 1; }
		npm run lint 2>/dev/null || echo "[deploy] WARN: lint skipped or not configured"
		;;
	cargo)
		echo "[deploy] detected Rust project — running cargo"
		cargo build --release || { echo "[deploy] FAIL: cargo build failed"; exit 1; }
		cargo test || { echo "[deploy] FAIL: cargo test failed"; exit 1; }
		cargo clippy 2>/dev/null || echo "[deploy] WARN: clippy skipped or not configured"
		;;
	pip)
		echo "[deploy] detected Python project — running pytest"
		python3 -m pytest || { echo "[deploy] FAIL: pytest failed"; exit 1; }
		;;
	go)
		echo "[deploy] detected Go project — running go test"
		go build ./... || { echo "[deploy] FAIL: go build failed"; exit 1; }
		go test ./... || { echo "[deploy] FAIL: go test failed"; exit 1; }
		;;
	godot)
		echo "[deploy] detected Godot project — skipping build/test (run Godot headless tests manually)"
		;;
	*)
		echo "[deploy] no recognized project type — skipping build/test"
		;;
esac

# --- 3. schema health (gated: a real failure BLOCKS the release) --------------
# The gate's exit codes are a contract (see the header of schema-health-check.mjs):
#   0 = ran and passed; 2 = skipped (no database configured — loud, non-blocking);
#   1 (or anything else) = the gate evaluated and FAILED. The failure must stop
# the pipeline: publishing over a gate that said "blocked" is the exact
# silent-success shape this framework exists to refuse.
if [ -f "$ROOT/scripts/schema-health-check.mjs" ]; then
	set +e
	node "$ROOT/scripts/schema-health-check.mjs"
	SCHEMA_RC=$?
	set -e
	if [ "$SCHEMA_RC" -eq 0 ]; then
		echo "[deploy] schema health OK."
	elif [ "$SCHEMA_RC" -eq 2 ]; then
		echo "[deploy] schema health SKIPPED (no database configured) — recorded as a skip, not a pass."
	else
		echo "[deploy] FAIL: schema health gate failed (rc=$SCHEMA_RC) — the gate said blocked; the pipeline stops here." >&2
		exit 1
	fi
fi

echo "[deploy] gate complete."

# --- 4. version bump ----------------------------------------------------------
cd "$PROJECT_ROOT"
if [ -f "package.json" ]; then
	CURRENT_VERSION="$(node -e "console.log(require('./package.json').version)")"
	if [[ "$CURRENT_VERSION" != "$NEW_VERSION" ]]; then
		echo "[deploy] bumping package.json $CURRENT_VERSION → v$NEW_VERSION"
		npm version "$NEW_VERSION" --no-git-tag-version
	fi
elif [ -f "Cargo.toml" ]; then
	CURRENT_VERSION="$(grep '^version' Cargo.toml | head -1 | sed 's/.*"\(.*\)".*/\1/')"
	if [[ "$CURRENT_VERSION" != "$NEW_VERSION" ]]; then
		sed -i.bak "s/^version = .*/version = \"$NEW_VERSION\"/" Cargo.toml
		rm -f Cargo.toml.bak
		echo "[deploy] bumped Cargo.toml → v$NEW_VERSION"
	fi
elif [ -f "pyproject.toml" ]; then
	CURRENT_VERSION="$(grep '^version' pyproject.toml | head -1 | sed 's/.*"\(.*\)".*/\1/')"
	if [[ "$CURRENT_VERSION" != "$NEW_VERSION" ]]; then
		sed -i.bak "s/^version = .*/version = \"$NEW_VERSION\"/" pyproject.toml
		rm -f pyproject.toml.bak
		echo "[deploy] bumped pyproject.toml → v$NEW_VERSION"
	fi
else
	echo "[deploy] no recognized manifest — skipping version bump (set manually)"
fi

# doc-version-01: VERSION and CHANGELOG.md are release-truth artifacts this
# pipeline owns, and they update in the same step as the manifest — a VERSION
# left at a hand-set value is exactly how it came to disagree with the tag.
# The CHANGELOG fold is a pure insert: the [Unreleased] body becomes this
# release's notes under a dated heading, and an empty [Unreleased] stays on top.
if [ -f "VERSION" ]; then
	CURRENT_VERSION="$(tr -d '[:space:]' < VERSION)"
	if [[ "$CURRENT_VERSION" != "$NEW_VERSION" ]]; then
		printf '%s\n' "$NEW_VERSION" > VERSION
		echo "[deploy] bumped VERSION $CURRENT_VERSION → v$NEW_VERSION"
	fi
fi
if [ -f "CHANGELOG.md" ]; then
	if ! grep -q '^## \[Unreleased\]' CHANGELOG.md; then
		echo "[deploy] FAIL: CHANGELOG.md has no '## [Unreleased]' section to fold — doc-version-01 requires the release pipeline to update every artifact it owns" >&2
		exit 1
	fi
	if grep -q "^## \[$NEW_VERSION\]" CHANGELOG.md; then
		echo "[deploy] FAIL: CHANGELOG.md already has a '## [$NEW_VERSION]' section — refusing to double-fold a release claim" >&2
		exit 1
	fi
	RELEASE_DATE="$(date -u +%Y-%m-%d)"
	# The fold moves the [Unreleased] body under the new dated heading; an
	# empty body would publish an empty release (END refuses). Fold first only (FAIL-2a9c7e05).
	awk -v ver="$NEW_VERSION" -v date="$RELEASE_DATE" '
		/^## \[Unreleased\]/ && !folded { print; print ""; print "## [" ver "] - " date; insec = 1; folded = 1; next }
		insec && /^## \[/ { insec = 0 }
		insec && NF { found = 1 }
		{ print }
		END { exit !found }
	' CHANGELOG.md > CHANGELOG.md.fold.tmp && mv CHANGELOG.md.fold.tmp CHANGELOG.md || {
		echo "[deploy] FAIL: [Unreleased] is empty — refusing to publish v$NEW_VERSION" >&2; exit 1; }
	echo "[deploy] folded CHANGELOG.md [Unreleased] into v$NEW_VERSION ($RELEASE_DATE)"
fi

# --- 5. commit + tag + push ---------------------------------------------------
cd "$PROJECT_ROOT"
# --ignore-submodules=dirty mirrors the clean-tree gate: the release commit
# exists to capture THIS release's version bump, not a dirty submodule's
# working content (rel-target-01).
if ! git diff --quiet --ignore-submodules=dirty; then
	echo "[deploy] committing version bump"
	git add -A
	bash scripts/release_preflight.sh
	git commit -m "chore(release): v$NEW_VERSION"
fi

TAG="v$NEW_VERSION"
if ! git rev-parse -q --verify "refs/tags/$TAG" >/dev/null; then
	git tag -a "$TAG" -m "Release v$NEW_VERSION"
fi

# doc-version-01: tag ⇄ VERSION ⇄ CHANGELOG agreement, verified where the tag
# is created and again before publish — disagreeing version truth must fail
# the deploy, never ship and get explained afterwards.
if [ -f "VERSION" ]; then
	VERSION_CONTENT="$(tr -d '[:space:]' < VERSION)"
	if [[ "v$VERSION_CONTENT" != "$TAG" ]]; then
		echo "[deploy] FAIL: doc-version-01 — tag $TAG does not agree with VERSION ($VERSION_CONTENT); refusing to publish disagreeing version artifacts" >&2
		exit 1
	fi
	echo "[deploy] tag $TAG agrees with VERSION ($VERSION_CONTENT)"
fi
if [ -f "CHANGELOG.md" ]; then
	HEADING_COUNT="$(grep -c "^## \[$NEW_VERSION\]" CHANGELOG.md || true)"
	[ "$HEADING_COUNT" -eq 1 ] || { echo "[deploy] FAIL: doc-version-01 — CHANGELOG.md has $HEADING_COUNT '## [$NEW_VERSION]' headings for tag $TAG; want exactly 1 (FAIL-2a9c7e05)" >&2; exit 1; }
fi

echo "[deploy] pushing commits + tag"
CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)

# Capture stderr instead of discarding it: `2>/dev/null` hid the real reason a
# push failed and made every failure look like a missing upstream. Distinguish
# "no upstream configured" (retry with -u) from any other error (abort, showing
# what git actually said) — a push failure must abort while publish is un-done.
PUSH_ERR="$(mktemp)"
trap 'rm -f "$PUSH_ERR"' EXIT
if ! git push --follow-tags 2>"$PUSH_ERR"; then
	if grep -qiE 'no upstream branch|set-upstream|has no upstream' "$PUSH_ERR"; then
		echo "[deploy] no upstream for '$CURRENT_BRANCH' — retrying with --set-upstream"
		if ! git push --set-upstream origin "$CURRENT_BRANCH" --follow-tags 2>"$PUSH_ERR"; then
			echo "[deploy] ERROR: push failed even with --set-upstream:" >&2
			cat "$PUSH_ERR" >&2
			exit 1
		fi
	else
		echo "[deploy] ERROR: git push failed — aborting before publish:" >&2
		cat "$PUSH_ERR" >&2
		exit 1
	fi
fi
rm -f "$PUSH_ERR"

# --- 5b. verify the tag actually reached the remote ---------------------------
# `git push --follow-tags` pushes ANNOTATED tags only, and reports success
# either way. A tag left behind strands the source of a published artifact, so
# prove it is upstream, retry explicitly, then re-verify before publishing.
if ! git ls-remote --exit-code --tags origin "refs/tags/$TAG" >/dev/null 2>&1; then
	echo "[deploy] tag $TAG not on remote after --follow-tags — pushing it explicitly"
	if ! git push origin "$TAG"; then
		echo "[deploy] ERROR: explicit tag push failed — aborting before publish" >&2
		exit 1
	fi
fi
if ! git ls-remote --exit-code --tags origin "refs/tags/$TAG" >/dev/null 2>&1; then
	echo "[deploy] ERROR: tag $TAG still not on remote — refusing to publish an unpushed release" >&2
	exit 1
fi
echo "[deploy] commit + tag $TAG confirmed on remote."

# --- 5c. ARTIFACT VERIFY (manifest-driven; skips when unconfigured) -----------
# A published version is IMMUTABLE. Package managers will happily produce a
# well-formed archive with the built binary missing — the failure then surfaces
# at install time, for every user, on a version that cannot be recalled. When
# .guardrails/release-artifact-contract.json exists we pack, list the archive,
# and prove the required entries are really inside it BEFORE publishing.
# When it does not exist, we skip and continue (nothing to assert).
cd "$PROJECT_ROOT"
ARTIFACT_CONTRACT="$ROOT/.guardrails/release-artifact-contract.json"
if [ ! -f "$ARTIFACT_CONTRACT" ]; then
	echo "[deploy] no release-artifact-contract.json — skipping artifact verify"
else
	echo "[deploy] ARTIFACT VERIFY: packing and inspecting the release artifact"

	# Read the contract with python3 (already a DevGate dependency).
	contract_field() {
		python3 -c "
import json, sys
doc = json.load(open(sys.argv[1]))
val = doc.get(sys.argv[2])
if isinstance(val, list):
    print('\n'.join(str(v) for v in val))
elif val is not None:
    print(val)
" "$ARTIFACT_CONTRACT" "$1"
	}

	ARTIFACT_GLOB="$(contract_field artifact_glob)"
	ENTRY_PREFIX="$(contract_field entry_prefix)"
	MUST_CONTAIN="$(contract_field must_contain)"
	if [ -z "${MUST_CONTAIN//[[:space:]]/}" ]; then
		echo "[deploy] ERROR: $ARTIFACT_CONTRACT is misconfigured — must_contain is empty or missing." >&2
		exit 1
	fi

	# Per-package-manager pack + listing command. Each branch sets PACK_CMD (may
	# be empty when the artifact is pre-built) and LIST_MODE.
	PACK_CMD=""
	LIST_MODE="skip"
	if [ -f "package.json" ]; then
		PACK_CMD="npm pack"
		LIST_MODE="tar"
	elif [ -f "Cargo.toml" ]; then
		PACK_CMD="cargo package --allow-dirty"
		LIST_MODE="cargo-list"
	elif [ -f "pyproject.toml" ] || [ -f "setup.py" ]; then
		PACK_CMD="python3 -m build"
		LIST_MODE="python-dist"
	else
		echo "[deploy] no recognized packer — skipping artifact verify"
	fi

	if [ "$LIST_MODE" != "skip" ]; then
		if [ -n "$PACK_CMD" ]; then
			echo "[deploy]   packing: $PACK_CMD"
			$PACK_CMD >/dev/null 2>&1 || {
				echo "[deploy] ERROR: '$PACK_CMD' failed — cannot verify artifact" >&2
				exit 1
			}
		fi

		# Produce the archive entry listing.
		ARTIFACT_LISTING=""
		if [ "$LIST_MODE" = "cargo-list" ]; then
			# cargo prints the packaged file list directly (no prefix in output).
			ARTIFACT_LISTING="$(cargo package --list --allow-dirty 2>/dev/null)" || {
				echo "[deploy] ERROR: 'cargo package --list' failed" >&2
				exit 1
			}
			ARTIFACT_PATH="(cargo package --list)"
		else
			# Resolve the packed artifact via the contract glob (newest match).
			ARTIFACT_PATH=""
			for candidate in $(ls -t $ARTIFACT_GLOB 2>/dev/null); do
				ARTIFACT_PATH="$candidate"
				break
			done
			if [ -z "$ARTIFACT_PATH" ]; then
				echo "[deploy] ERROR: no artifact matched '$ARTIFACT_GLOB' after packing" >&2
				exit 1
			fi
			echo "[deploy]   artifact: $ARTIFACT_PATH"
			case "$ARTIFACT_PATH" in
				*.tgz|*.tar.gz)
					ARTIFACT_LISTING="$(tar -tzf "$ARTIFACT_PATH")" || {
						echo "[deploy] ERROR: could not list $ARTIFACT_PATH" >&2; exit 1; }
					;;
				*.tar)
					ARTIFACT_LISTING="$(tar -tf "$ARTIFACT_PATH")" || {
						echo "[deploy] ERROR: could not list $ARTIFACT_PATH" >&2; exit 1; }
					;;
				*.whl|*.zip)
					ARTIFACT_LISTING="$(unzip -Z1 "$ARTIFACT_PATH" 2>/dev/null || python3 -c "
import sys, zipfile
print('\n'.join(zipfile.ZipFile(sys.argv[1]).namelist()))
" "$ARTIFACT_PATH")" || {
						echo "[deploy] ERROR: could not list $ARTIFACT_PATH" >&2; exit 1; }
					;;
				*)
					echo "[deploy] WARN: unknown artifact type '$ARTIFACT_PATH' — skipping entry check"
					LIST_MODE="skip"
					;;
			esac
		fi
	fi

	if [ "$LIST_MODE" != "skip" ]; then
		# Every must_contain entry must be an EXACT line in the listing.
		MISSING=0
		while IFS= read -r required; do
			[ -n "$required" ] || continue
			expected="${ENTRY_PREFIX}${required}"
			if printf '%s\n' "$ARTIFACT_LISTING" | grep -Fqx "$expected"; then
				echo "[deploy]   ✓ $expected present"
			else
				echo "[deploy]   ✗ MISSING: $expected" >&2
				MISSING=$((MISSING + 1))
			fi
		done <<-EOF
			$(contract_field must_contain)
		EOF

		if [ "$MISSING" -gt 0 ]; then
			echo "[deploy] --- full artifact listing ($ARTIFACT_PATH) ---" >&2
			printf '%s\n' "$ARTIFACT_LISTING" >&2
			echo "[deploy] ERROR: $MISSING required entr(ies) missing from the artifact." >&2
			echo "[deploy] Refusing to publish an incomplete package (a published version is immutable)." >&2
			exit 1
		fi

		# Executable bits: a non-executable launcher breaks the installer's spawn.
		while IFS= read -r execpath; do
			[ -n "$execpath" ] || continue
			if [ ! -e "$execpath" ]; then
				echo "[deploy] ERROR: must_be_executable path does not exist: $execpath" >&2
				exit 1
			fi
			if [ ! -x "$execpath" ]; then
				echo "[deploy] ERROR: $execpath is not executable — installs would fail" >&2
				exit 1
			fi
			echo "[deploy]   ✓ $execpath is executable"
		done <<-EOF
			$(contract_field must_be_executable)
		EOF

		echo "[deploy] artifact verify OK."
	fi
fi

# --- 6. publish ---------------------------------------------------------------
cd "$PROJECT_ROOT"
if [ -f "package.json" ]; then
	echo "[deploy] publishing to npm"
	npm publish
elif [ -f "Cargo.toml" ]; then
	echo "[deploy] publishing to crates.io"
	cargo publish
elif [ -f "pyproject.toml" ] || [ -f "setup.py" ]; then
	echo "[deploy] publishing to PyPI"
	# rel-upload-01: exactly-once upload semantics live in the publish leg
	# (split to scripts/publish_pypi.sh for the file-size gate): reversible
	# build preparation BEFORE the one immutable upload, abort on the first
	# failed upload with an honest unknown-remote-state report, no retry.
	bash "$ROOT/scripts/publish_pypi.sh" "$PROJECT_ROOT" "$NEW_VERSION"
else
	echo "[deploy] no recognized package manager — tag v$NEW_VERSION is pushed. Publish manually if needed."
fi

echo "[deploy] published v$NEW_VERSION."

# --- 7. GitHub release --------------------------------------------------------
cd "$PROJECT_ROOT"
if ! command -v gh >/dev/null 2>&1; then
	echo "[deploy] ERROR: gh CLI not installed — refusing to claim a GitHub release." >&2
	exit 1
fi
echo "[deploy] creating GitHub release $TAG"
PREV_TAG=$(git describe --tags --abbrev=0 "$TAG^" 2>/dev/null || true)
RANGE="$TAG"
if [ -n "$PREV_TAG" ]; then RANGE="$PREV_TAG..$TAG"; fi
RELEASE_NOTES=$(git log --pretty=format:"- %s" "$RANGE" 2>/dev/null | grep -vE "^- chore\(release\)" | sed -n '1,15p' || true)
RELEASE_NOTES="${RELEASE_NOTES:-(no commit notes extracted)}"
# The tag workflow and this command can race to create the same release.
# The view below, not create's exit alone, is the authoritative proof.
if ! gh release view "$TAG" --json url --jq .url >/dev/null 2>&1; then
	gh release create "$TAG" --title "v$NEW_VERSION" --notes "$(printf '## What changed\n\n%s' "$RELEASE_NOTES")" || true
fi
gh release view "$TAG" --json url --jq .url || {
	echo "[deploy] ERROR: GitHub Release $TAG could not be created or verified" >&2
	exit 1
}

echo
echo "============================================================"
echo " PUBLISHED v$NEW_VERSION"
echo "============================================================"
echo "[deploy] done."
