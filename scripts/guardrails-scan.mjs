#!/usr/bin/env node
// spec: gate-rstest-01
// DevGate guardrails pattern scanner — language-agnostic.
// Scans the PARENT project's source files (not DevGate's own directory).
// Loads .guardrails/prevention-rules/pattern-rules.json and checks all source
// files against enabled error/critical rules.
// Supports inline `// guardrails-allow RULE-ID: <reason>` annotations and
// file-scope `//! guardrails-allow-file RULE-ID: <reason>` declarations.

import { readFileSync, existsSync } from "node:fs";
import { execFileSync, spawnSync } from "node:child_process";
import { join, dirname, resolve, basename } from "node:path";
import { fileURLToPath } from "node:url";

import {
	globMatch,
	globMatchesAny,
	lineHasAllow,
	loadIgnorePatterns,
	loadSkipDirs,
	mergeRuleOverlay,
	projectRootFor,
	readRulesFile,
	walk,
} from "./lib/gate_common.mjs";

// DevGate root (where this script lives — <project>/.devgate/)

// The uniform gate report (gate-report-01..03): the verdict becomes the
// digest-bound report line every gate prints.
function reportedExit(code) {
	// The report is best-effort: the ENFORCEMENT never depends on the
	// reporter (a fixture that copies the scanner without the reporter still
	// gets the gate's verdict — the report degrades to a note, never to a
	// different exit code).
	const here = dirname(fileURLToPath(import.meta.url));
	// The reporter lives BESIDE the scanner (scripts/gate_report.py in both
	// layouts — the hub's scripts/ and the host's .devgate/scripts/); the old
	// `..` aimed one level above the scanner dir, where no reporter exists,
	// and every run degraded to the note instead of the report line (the
	// census's five gates that bound no sha256, G8).
	const reporter = join(here, "gate_report.py");
	if (!existsSync(reporter)) {
		console.error(`gate-report: unavailable (no ${reporter}) — the verdict stands without the report`);
		process.exit(code);
	}
	const result = code === 0 ? "OK" : code === 3 ? "NOT_RUN" : "FAIL";
	const r = spawnSync("python3", [reporter,
		"--name", "pattern-scan", "--result", result, "--subject-tree",
		"--standard", join(here, "guardrails-scan.mjs")], { stdio: "inherit" });
	process.exit(r.status ?? code);
}

const devgateRoot = join(dirname(fileURLToPath(import.meta.url)), "..");

// Project root by layout contract — this scanner carried the first fix for the
// ancestor-walk-up escape (a clean submodule checkout or a run inside the
// DevGate repo landed on a grandparent like /mnt/data/git and scanned every
// sibling repo). The contract now lives in ONE shared module all scanners
// import, so a future scanner cannot reintroduce the walk-up by copy-pasting
// the old two lines. tests/test_scanner_root_anchor.mjs locks the contract.
const projectRoot = projectRootFor(devgateRoot);
// Rule sources: DevGate's bundled baseline plus the PROJECT's .guardrails/
// overlay merged on top — an overlay entry replaces a same-rule_id bundled
// entry (so a game can retune severity or fix a false positive without
// editing the submodule), new ids append. Set GUARDRAILS_RULES to a
// pattern-rules.json path to collapse to that single file with no merge —
// same contract as gate_overlay.py on the Python side.
const bundledRulesPath = join(devgateRoot, ".guardrails", "prevention-rules", "pattern-rules.json");
const overlayRulesPath = join(projectRoot, ".guardrails", "prevention-rules", "pattern-rules.json");

// Source file extensions to scan (language-agnostic). .mjs/.cjs join 2026-09-26:
// DevGate's own first-party JS is 100% .mjs (8 tracked files, zero .js), so
// without these the pattern gate evaluated NONE of this repo's JavaScript and
// reported "clean" — the same permanently-empty shape semantic-scan had (its
// fix + pin: see tests/test_scanner_root_anchor.mjs section on the count 3→11).
const SOURCE_EXTENSIONS = [".ts", ".js", ".py", ".rs", ".go", ".gd", ".java", ".kt", ".rb", ".php", ".jsx", ".tsx", ".svelte", ".zig", ".mjs", ".cjs", ".html"];

// Scope contract is DATA, single source of truth (fw-scope-01): one
// definition in .guardrails/scope.json, loaded by gate_common.loadSkipDirs.
const SKIP_DIRS = loadSkipDirs({ devgateRoot, projectRoot });

function loadRules() {
	let rules;
	const explicit = process.env.GUARDRAILS_RULES;
	if (explicit) {
		rules = readRulesFile(explicit); // single source, no merge
	} else {
		rules = readRulesFile(bundledRulesPath);
		// In DevGate standalone the project root IS the devgate root — the
		// "overlay" is the same file; merging it with itself is a no-op, so skip.
		const overlay = resolve(overlayRulesPath) === resolve(bundledRulesPath) ? [] : readRulesFile(overlayRulesPath);
		if (overlay.length) {
			rules = mergeRuleOverlay(rules, overlay);
		}
	}
	return rules.filter(
		(r) => r.enabled !== false && ["critical", "error", "warning"].includes(r.severity),
	);
}

function ruleAppliesTo(rule, file) {
	const rel = file.startsWith(projectRoot + "/") ? file.slice(projectRoot.length + 1) : file;
	// exclude_glob is the rule's boundary-file exemption contract — honored
	// for every rule shape, with or without file_glob (regression_check.py
	// rules_for_file agrees; a divergence here made one rule fire in one
	// scanner and not the other, 2026-10-27). The plural spelling is accepted
	// too: silent-success families and several consumer pattern-rule files use
	// `exclude_globs`, and a key the scanner never read silently widened those
	// rules (2026-12-17).
	const excludes = rule.exclude_glob ?? rule.exclude_globs;
	if (Array.isArray(excludes) && excludes.length > 0 && globMatchesAny(excludes, rel, basename(file))) return false;
	const globs = rule.file_glob;
	if (!Array.isArray(globs) || globs.length === 0) return true;
	// A bare-extension glob like "*.go" must reach nested files, not just the
	// project root — without the basename arm, "*.go" anchored to "[^/]*" matches
	// nothing nested and every glob-scoped rule is silently dead on a real tree.
	if (!globMatchesAny(globs, rel, basename(file))) return false;
	return true;
}

function relTo(root, file) {
	return file.startsWith(root + "/") ? file.slice(root.length + 1) : file;
}

function isIgnored(file, root, patterns) {
	if (patterns.length === 0) return false;
	const rel = relTo(root, file);
	const base = basename(file);
	return patterns.some((pat) =>
		pat.endsWith("/")
			? rel.startsWith(pat) || rel === pat.slice(0, -1)
			: globMatch(pat, rel) || globMatch(pat, base),
	);
}

// Test-code scope for error/critical rules (MC2 incident, 2026-09-09): a
// scanner that fires production rules on test fixtures gets waived into
// meaninglessness. Test FILES are skipped entirely for error/critical rules;
// inside a non-test Rust file, #[cfg(test)] mod blocks are blanked line-for-
// line so reported line numbers stay accurate. Style rules (warning severity)
// still scan everything — println! in a test is still noise worth reporting.
function isTestFile(rel) {
	const base = basename(rel);
	if (/(^|\/)tests?\//.test(rel)) return true; // Rust integration + pytest dirs
	if (base.endsWith("_test.go") || base.endsWith("_test.rs") || base.endsWith("_test.py") || base.endsWith("_test.zig")) return true;
	if (base === "tests.rs" || /_tests\.rs$/.test(base)) return true; // Rust sibling cfg(test) modules
	if (/^(conftest|test_.*|.*\.test\.|.*\.spec\.)/.test(base)) return true;
	// Shared test-fixture modules (JS/TS convention `*-test-helpers.ts` /
	// `*-test-utils.ts`, e.g. vbrainstorm's space-test-helpers.ts and
	// invite-test-helpers.ts) hold test harness code only — synthetic
	// Request builders, in-memory DB shims — never production behavior.
	// Measured 2026-10-27: PREVENT-029 fired on a fixture module's
	// `new Request(`http://localhost…`)` while the equivalent line in a
	// `*.test.ts` file was correctly exempt. Test paths carry no production
	// pattern obligations; the fixture-module naming is part of that.
	if (/(^|[.-])test[-_]?(helpers|utils)\.(ts|tsx|js|jsx|mjs|cjs)$/i.test(base)) return true;
	return false;
}

// Brace-count #[cfg(test)] … mod { … } regions to their closing brace and
// blank those lines (keeping indices stable). Braces inside the module are
// balanced, so cumulative depth returns to 0 only at the module's own `}`.
// The block cannot close until its opening brace has been seen: Rust lets
// attributes sit between #[cfg(test)] and `mod … {` (e.g.
// #[cfg(test)] #[allow(clippy::unwrap_used)] mod tests {), and those lines
// carry zero braces — without `started`, depth still 0 exits the region on the
// first such attribute and the whole test module is then scanned as production.
function blankTestModulesRust(lines) {
	const out = [];
	let depth = 0;
	let inBlock = false;
	let started = false;
	for (const line of lines) {
		if (!inBlock && /#\[cfg\(test\)\]/.test(line)) {
			// The module can open ON the attribute line (`#[cfg(test)] mod
			// tests {`), so that line's braces count too — ignoring them left
			// the region open forever and blanked every production line after
			// the module (measured: line 5 of a 5-line file vanished).
			const open = (line.match(/\{/g) || []).length;
			const close = (line.match(/\}/g) || []).length;
			out.push("");
			if (open > 0) {
				depth = open - close;
				started = depth > 0;
				// A fully inline module (`#[cfg(test)] mod t { … }`) opened
				// and closed on this line: the region is already complete.
				inBlock = started;
			} else if (/mod\s+[A-Za-z0-9_]+\s*;/.test(line)) {
				// `#[cfg(test)] mod tests;` — declaration and attribute on
				// one line: no body follows, the region is already complete.
				inBlock = false;
			} else {
				inBlock = true;
				started = false;
				depth = 0;
			}
			continue;
		}
		if (inBlock) {
			// An out-of-line declaration (`mod tests;`) has no body to blank:
			// the attribute qualified a module defined in its own file, and
			// everything after the declaration is production again. Without
			// this exit the whole rest of the file was blanked.
			if (!started && /^\s*(pub(\([^)]*\))?\s+)?mod\s+[A-Za-z0-9_]+\s*;/.test(line)) {
				out.push("");
				inBlock = false;
				continue;
			}
			depth += (line.match(/\{/g) || []).length - (line.match(/\}/g) || []).length;
			if (depth > 0) started = true;
			out.push("");
			if (started && depth <= 0) inBlock = false;
			continue;
		}
		out.push(line);
	}
	return out;
}

// File-scope suppression: a `//! guardrails-allow-file RULE-ID: <reason>`
// declaration in the file header exempts the ENTIRE file for that rule.
// radcode's own gate (scripts/guardrails_rules.py) has shipped this since the
// PREVENT-RAD-001..004 overlay landed; the framework scanner honored only the
// line-level form, so every annotated file got re-flagged on each sweep (92
// false blocking findings on radcode alone). The reason is mandatory — a bare
// `guardrails-allow-file RULE:` with no justification is not an exemption —
// and prose reasons that wrap onto following comment lines are joined before
// the check. Only the header is consulted so the declaration stays visible to
// a reader who never scrolls.
const FILE_SCOPE_MAX_LINES = 20;
const FILE_SCOPE_RE = /\/\/[/!]?\s*guardrails-allow-file\s+([A-Z0-9-]+)\s*:\s*(.*)$/;

function fileScopeExemptions(lines) {
	const out = new Set();
	const header = lines.slice(0, FILE_SCOPE_MAX_LINES);
	for (let i = 0; i < header.length; i++) {
		const m = FILE_SCOPE_RE.exec(header[i]);
		if (!m) continue;
		const parts = [m[2].trim()];
		for (let j = i + 1; j < header.length; j++) {
			const next = header[j].trim();
			if (!(next.startsWith("//") || next.startsWith("/*") || next.startsWith("*"))) break;
			if (FILE_SCOPE_RE.test(next)) break;
			const body = next.replace(/^\/[/!]?\s*/, "").trim();
			if (!body) break;
			parts.push(body);
		}
		if (parts.join(" ").trim()) out.add(m[1]);
	}
	return out;
}

function trackedFiles(root) {
	// Git index = what would actually be published. Returns null when the tree
	// is not a git checkout (fixture dirs) so callers can skip the check
	// rather than silently pass on the wrong file set.
	try {
		const out = execFileSync("git", ["ls-files"], { cwd: root, encoding: "utf-8", stdio: ["ignore", "pipe", "pipe"] });
		return out.split("\n").filter(Boolean);
	} catch {
		return null;
	}
}

function walkProject(dir, ignorePatterns = []) {
	// Shared walk (EACCES-safe, no symlinked dirs) with this scanner's accept set.
	return walk(dir, {
		skipDirs: SKIP_DIRS,
		accept: (name) => {
			const ext = "." + name.split(".").pop();
			return SOURCE_EXTENSIONS.includes(ext) && !name.endsWith(".d.ts");
		},
		isIgnored: (p) => isIgnored(p, projectRoot, ignorePatterns),
	});
}

// Detect comment lines by file extension so marker-comment rules (TODO, FIXME)
// can opt in via scan_comments: true while all other rules skip comment-only lines.
// Handles: // (JS/TS/Rust/Go/Java/Kotlin), # (Python/Shell/Ruby), <!-- --> (HTML/XML),
// /* */ and <!-- --> on their own line, and trailing inline comments for // and #.
function isCommentLine(line, ext) {
	const trimmed = line.trim();
	if (trimmed === "") return false;
	// Full-line comments
	if (ext === ".py" || ext === ".rb" || ext === ".sh") {
		if (trimmed.startsWith("#")) return true;
	} else if (ext === ".html" || ext === ".xml" || ext === ".svg") {
		if (trimmed.startsWith("<!--")) return true;
	// .zig: Zig uses // line comments only, so it belongs in the same list as
	// the other // languages. It was missed when .zig joined SOURCE_EXTENSIONS,
	// which made doc comments mentioning @panic/std.debug.print fire as code.
	} else if ([".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".svelte", ".rs", ".go", ".java", ".kt", ".gd", ".php", ".zig"].includes(ext)) {
		if (trimmed.startsWith("//") || trimmed.startsWith("/*") || trimmed.startsWith("*")) return true;
	}
	// Inline trailing comments (// or # after code) are NOT stripped here —
	// a trailing comment on a code line is still a code line, and the code
	// portion is scanned. Only full-line comments are skipped. (An earlier
	// draft computed commentIdx/beforeComment here and discarded both, which
	// was a dead branch; removed rather than carried.)
	return false;
}

function main() {
	const rules = loadRules();
	if (rules.length && existsSync(overlayRulesPath) && !process.env.GUARDRAILS_RULES
		&& resolve(overlayRulesPath) !== resolve(bundledRulesPath)) {
		console.log(`GUARDRAILS: ${rules.length} rule(s) in effect (bundled baseline + ${relTo(projectRoot, overlayRulesPath)} overlay merged)`);
	}
	const ignorePatterns = loadIgnorePatterns(projectRoot);
	if (ignorePatterns.length > 0) console.log(`GUARDRAILS: honoring ${ignorePatterns.length} .guardrailsignore entr(y/ies)`);
	const files = walkProject(projectRoot, ignorePatterns);
	let violations = 0;
	let warnings = 0;
	const STRICT = process.argv.includes("--strict");
	for (const file of files) {
		const lines = readFileSync(file, "utf-8").split("\n");
		const rel = relTo(projectRoot, file);
		const testFile = isTestFile(rel);
		// File-scope exemptions are declared once in the header and apply to
		// every line of the file.
		const fileExempt = fileScopeExemptions(lines);
		// Rust keeps unit tests in the same file as production code; blank
		// #[cfg(test)] regions so error/critical rules see only production lines.
		const prodLines = !testFile && file.endsWith(".rs") ? blankTestModulesRust(lines) : lines;
		lines.forEach((line, i) => {
			for (const rule of rules) {
				if (!ruleAppliesTo(rule, file)) continue;
				if (fileExempt.has(rule.rule_id)) continue;
				const blocking = rule.severity !== "warning";
				// Error/critical rules do not apply to test code (see isTestFile).
				if (blocking && testFile) continue;
				// For Rust blocking rules, scan the cfg(test)-blanked line so a
				// violation inside #[cfg(test)] never counts. Blank ⇒ skip.
				const scanLine = blocking && file.endsWith(".rs") ? prodLines[i] : line;
				if (blocking && file.endsWith(".rs") && prodLines[i] === "") continue;
				// Skip comment-only lines unless the rule opts in via scan_comments.
				// Without this, doc comments explaining why a pattern exists fire the
				// rule on their own suppression examples.
				const ext = "." + file.split(".").pop();
				if (!rule.scan_comments && isCommentLine(scanLine, ext)) continue;
				if (lineHasAllow(scanLine, rule.rule_id)) continue;
				try {
					if (new RegExp(rule.pattern).test(scanLine)) {
						// forbidden_context suppresses the hit when the same line
						// carries its documented safe usage — same rule as
						// regression_check.py's check_diff_against_patterns. Without
						// this, info rules like PREVENT-020 (TODO without ticket)
						// fire on their own suppression examples.
						if (rule.forbidden_context && new RegExp(rule.forbidden_context).test(scanLine)) {
							// Test-scope inversion: when forbidden_context is test
							// vocabulary (test|spec|mock|…) the exclusion belongs to
							// tests. In a production file a line that merely matches
							// the context — a literal password assigned the
							// sample-key value against PREVENT-003's
							// (example|placeholder|test|…) — must NOT
							// silence the hit; it keeps the exclusion only when the
							// file is a test file or the line itself carries the
							// generic test words. (The earlier shape of this branch
							// was an empty if: the suppression above always ran and
							// production lines were silenced by their own context.)
							const testScoped = /(?:test|spec|mock|__tests__|bench)/i.test(rule.forbidden_context);
							const lineIsTest = /(?:test|spec|mock|__tests__|bench)/i.test(scanLine);
							if (!testScoped || testFile || lineIsTest) continue;
						}
						console.error(`[GUARDRAILS][${rule.severity}] ${rule.rule_id} ${rel}:${i + 1} — ${rule.message}`);
						if (rule.severity === "warning") {
							warnings++;
						} else {
							violations++;
						}
					}
				} catch { /* ignore bad regex */ }
			}
		});
	}

	// Committed-artifact checks against the git index (what would be published).
	// Walk-based checks above can't see a file the working tree deleted but git
	// still tracks, and can't tell a local-only file from one that got committed.
	// Skipped outside a git checkout (fixture dirs) so tests stay deterministic.
	const tracked = trackedFiles(projectRoot);
	// A scan that evaluated ZERO inputs — no content files AND no tracked
	// files — is NOT_RUN, never a green pass (the 2026-12-13 audit:
	// agent-guardrails-template's pattern-scan reported "pattern scan clean"
	// while its `extensions/` and `src/` did not exist and 5,001 .ts files
	// sat elsewhere in the tree). A tree whose only inputs are tracked
	// artifacts (a fixture carrying a bare `.env`) is still a real scan: the
	// committed-artifact checks below evaluate those.
	if (files.length === 0 && !(tracked && tracked.length)) {
		console.error(
			"GUARDRAILS: NOT_RUN — zero inputs scanned under " + projectRoot +
			" (an empty scan is a failure, never a green pass)");
		reportedExit(3);
	}
	if (tracked) {
		const reportedGenDirs = new Set();
		for (const t of tracked) {
			const base = basename(t);
			// .guardrailsignore scopes the tracked-file checks too, with ONE
			// carve-out: a bare `.env` can never be ignored — that check is the
			// framework's leak tripwire and the ignore file must not become a
			// bypass for it. Hygiene variants (.env.testing, .env-redacted, …)
			// stay ignorable.
			if (base !== ".env" && isIgnored(t, projectRoot, ignorePatterns)) continue;
			if (base.startsWith(".env") && !/\.(example|template|sample)$/.test(base) && !/template/i.test(base)) {
				console.error(`[GUARDRAILS][critical] COMMITTED-ENV ${t}:1 — .env file tracked in git`);
				violations++;
			}
			const gen = t.match(/(^|\/)(target|node_modules|__pycache__|\.venv|venv)\//);
			if (gen && !reportedGenDirs.has(gen[2])) {
				reportedGenDirs.add(gen[2]);
				console.error(`[GUARDRAILS][error] COMMITTED-GENERATED ${t} — generated directory tracked in git`);
				violations++;
			}
		}
	}

	if (warnings > 0) {
		console.error(`\nGUARDRAILS: ${warnings} warning(s)${STRICT ? " (blocking under --strict)" : " (non-blocking)"}.`);
	}
	if (violations > 0 || (STRICT && warnings > 0)) {
		console.error(`GUARDRAILS: ${violations} violation(s) found.`);
		reportedExit(1);
	}
	console.log("GUARDRAILS: pattern scan clean.");
}

try { main(); reportedExit(0); } catch (e) { console.error("guardrails-scan error:", e.message); reportedExit(1); }
