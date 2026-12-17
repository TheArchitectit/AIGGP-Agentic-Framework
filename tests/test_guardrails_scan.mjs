// Fixture tests for guardrails-scan.mjs — locks the corrected gate semantics.
//
// History these tests prevent from regressing:
//   * The glob matcher anchored "*" to a single path segment, so every
//     glob-scoped rule (*.go, *.py, …) silently matched nothing but
//     project-root files — the pattern scan reported "clean" on trees full of
//     violations. A gate that silently stops firing is worse than no gate, so
//     these tests assert the gate FIRES on known violations and stays SILENT
//     on the cases that must not trip it.
//   * forbidden_context was never honored, so rules fired on their own
//     suppression examples.
//   * There was no project-level ignore, so frozen/archived trees failed the
//     gate with violations nobody is allowed to fix.
//
// Run: node tests/test_guardrails_scan.mjs
import { execFileSync, spawnSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = join(dirname(fileURLToPath(import.meta.url)), "..");
const scanner = join(repoRoot, "scripts", "guardrails-scan.mjs");
const rules = join(repoRoot, ".guardrails", "prevention-rules", "pattern-rules.json");

// Fixture cleanup, and it must not throw.
//
// Two separate bugs live in a bare `rmSync(dir, { recursive: true, force: true })`
// here. On Windows a spawned node process can still hold a handle when the test
// reaches its cleanup, so the call raises EPERM -- hence maxRetries/retryDelay.
// And when it does throw, it aborts the WHOLE suite part-way: every later section
// silently never executes, and the suite reports failures without having reached
// them. That is how this file was losing 6 checks on Windows -- the run truncated
// at section 10b and sections 11-14, including the Zig coverage, were never
// evaluated at all.
//
// A leftover temp directory is not a test failure. Warn and carry on.
function cleanup(dir) {
	try {
		rmSync(dir, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 });
	} catch (e) {
		console.warn(`warn - could not remove fixture ${dir}: ${e.code || e.message}`);
	}
}

let failures = 0;
function check(name, cond, detail = "") {
	if (cond) console.log(`ok - ${name}`);
	else { failures++; console.error(`FAIL - ${name}${detail ? `: ${detail}` : ""}`); }
}

function makeProject(dir, files) {
	mkdirSync(join(dir, ".devgate", "scripts", "lib"), { recursive: true });
	mkdirSync(join(dir, ".devgate", ".guardrails", "prevention-rules"), { recursive: true });
	copyFileSync(scanner, join(dir, ".devgate", "scripts", "guardrails-scan.mjs"));
	// The scanner imports the shared root contract — a fixture that copies the
	// scanner without the lib fails at import, which is exactly the coupling
	// this line records.
	copyFileSync(join(repoRoot, ".guardrails", "scope.json"),
		join(dir, ".devgate", ".guardrails", "scope.json"));
	copyFileSync(join(repoRoot, "scripts", "lib", "project-root.mjs"),
		join(dir, ".devgate", "scripts", "lib", "project-root.mjs"));
	copyFileSync(join(repoRoot, "scripts", "lib", "gate_common.mjs"),
		join(dir, ".devgate", "scripts", "lib", "gate_common.mjs"));
	copyFileSync(rules, join(dir, ".devgate", ".guardrails", "prevention-rules", "pattern-rules.json"));
	writeFileSync(join(dir, "go.mod"), "module example.com/fixture\n\ngo 1.21\n");
	for (const [rel, content] of Object.entries(files)) {
		const p = join(dir, rel);
		mkdirSync(dirname(p), { recursive: true });
		writeFileSync(p, content);
	}
}

function runScan(dir, opts = {}) {
	// Must exec the COPY inside the fixture — the scanner resolves its project
	// root from its own file location, not from cwd.
	const local = join(dir, ".devgate", "scripts", "guardrails-scan.mjs");
	const args = opts.strict ? [local, "--strict"] : [local];
	const env = opts.rulesEnv
		? { ...process.env, GUARDRAILS_RULES: opts.rulesEnv }
		: process.env;
	const res = spawnSync("node", args, { cwd: dir, encoding: "utf-8", env });
	return { code: res.status ?? 1, out: res.stdout ?? "", err: res.stderr ?? "" };
}

// --- 1. glob-scoped rules fire on NESTED files (the core regression) --------
const dir1 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir1, {
	"internal/spawners/spawners.go": "package spawners\n\nvar x = string(rune('0' + 3))\n",
	"main.go": "package main\n\nfunc main() {}\n",
});
let r = runScan(dir1);
check("nested *.go violation blocks the scan", r.code === 1);
check("finding names the nested file and rule", r.err.includes("PREVENT-030") && r.err.includes("internal/spawners/spawners.go"));
cleanup(dir1);

// --- 2. exclude_glob keeps the rule quiet on matching files -----------------
// Same violating line in a test file and a production file: the *_test.go
// exclusion must silence exactly one of them.
const dir2 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir2, {
	"internal/store/store.go": "package store\n\nfunc Save() {\n\tx, _ := loadRecord()\n\t_ = x\n}\n",
	"internal/store/store_test.go": "package store\n\nfunc TestSave(t *T) {\n\tx, _ := loadRecord()\n\t_ = x\n}\n",
});
r = runScan(dir2);
check("PREVENT-009 fires on production discard", r.err.includes("internal/store/store.go"));
check("PREVENT-009 excludes *_test.go", !r.err.includes("internal/store/store_test.go"));
cleanup(dir2);

// --- 3. guardrails-allow annotation (same line) suppresses ------------------
const dir3 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir3, {
	"internal/spawners/spawners.go": "package spawners\n\nvar x = string(rune('0' + 3)) // guardrails-allow PREVENT-030: fixture\n",
});
r = runScan(dir3);
check("allow annotation suppresses", r.code === 0);
cleanup(dir3);

// --- 4. forbidden_context suppresses the hit --------------------------------
const dir4 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir4, {
	"internal/py/bare.py": "try:\n    pass\nexcept Exception:\n    pass\n",
});
r = runScan(dir4);
check("forbidden_context (Exception) suppresses PREVENT-007", !r.err.includes("PREVENT-007"));
cleanup(dir4);

// --- 4b. test-scope inversion: production is not silenced by context words --
// PREVENT-003's forbidden_context is test VOCABULARY (example|…|test|sample|…).
// With the empty-guard shape, the suppression ran unconditionally, so
// `password = "sample_key"` in a PRODUCTION file was silenced by the word
// "sample" — the case the guard's comment says must stand. The test file
// keeps the exclusion.
const dir4b = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir4b, {
	"internal/conf/prod.py": "password = \"sample_key\"\n",
	"tests/conf/fixture.py": "password = \"sample_key\"\n",
});
r = runScan(dir4b);
check("4b: production line silenced only by context words still fires PREVENT-003",
	r.err.includes("internal/conf/prod.py") && r.err.includes("PREVENT-003"));
check("4b: the same line in a test file stays suppressed",
	!r.err.includes("tests/conf/fixture.py"));
cleanup(dir4b);

// --- 5. .guardrailsignore scopes the walk -----------------------------------
const dir5 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir5, {
	"archive/python/bare.py": "try:\n    pass\nexcept:\n    pass\n",
	"pkg/keep.py": "try:\n    pass\nexcept:\n    pass\n",
});
writeFileSync(join(dir5, ".guardrailsignore"), "# frozen legacy\narchive/\n");
r = runScan(dir5);
check(".guardrailsignore excludes archive/, keeps pkg/", r.code === 1 && !r.err.includes("archive/python/bare.py") && r.err.includes("pkg/keep.py"));
cleanup(dir5);

// --- 6. project overlay MERGES over the bundled baseline --------------------
// A game repo carries its own .guardrails/prevention-rules/pattern-rules.json
// next to the .devgate/ submodule. Baseline rules must keep firing, overlay
// rules must fire too, and an overlay entry sharing a baseline rule_id must
// REPLACE it (retuned severity/message) rather than double-report.
const dir6 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir6, {
	"internal/spawners/spawners.go": "package spawners\n\nvar x = string(rune('0' + 3))\n",
	"model/player.rs": "fn nearest(q: &[Enemy]) -> f32 {\n\tfor e in &q { distance(e) }\n}\n",
});
mkdirSync(join(dir6, ".guardrails", "prevention-rules"), { recursive: true });
writeFileSync(join(dir6, ".guardrails", "prevention-rules", "pattern-rules.json"), JSON.stringify({
	version: "1.0.0",
	rules: [
		// NEW id → appended: fires on the .rs file only the overlay knows about
		{ rule_id: "PREVENT-XI-001", name: "linear nearest scan", enabled: true, pattern: "for .* in &.*\\{", severity: "error", file_glob: ["*.rs"], message: "O(n) nearest scan", suggestion: "spatial hash" },
		// SAME id as bundled PREVENT-030 → replaces it: severity downgraded to warning here
		{ rule_id: "PREVENT-030", name: "rune digit", enabled: true, pattern: "string\\(rune\\('0'\\s*\\+", severity: "warning", file_glob: ["*.go"], message: "retuned by project overlay", suggestion: "simplify" },
	],
}));
r = runScan(dir6);
check("overlay: new rule_id fires (PREVENT-XI-001)", r.err.includes("PREVENT-XI-001"));
check("overlay: merge banner shown", r.out.includes("overlay merged"));
// If same-id REPLACED worked: the .go hit is a warning (0 errors from 030) and
// the .rs hit is the one error. Replacement failure would show 2 violations.
check("overlay: same-id entry REPLACED severity (error→warning)", r.err.includes("1 warning(s)") && r.err.includes("1 violation(s)"));
check("overlay: replaced entry uses overlay message", r.err.includes("retuned by project overlay"));
check("overlay: scan blocks on the appended rule", r.code === 1);
cleanup(dir6);

// --- 7. explicit GUARDRAILS_RULES env collapses to a single file ------------
const dir7 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir7, {
	"internal/spawners/spawners.go": "package spawners\n\nvar x = string(rune('0' + 3))\n",
	"model/player.rs": "fn nearest(q: &[Enemy]) -> f32 {\n\tfor e in &q { distance(e) }\n}\n",
});
mkdirSync(join(dir7, ".guardrails", "prevention-rules"), { recursive: true });
writeFileSync(join(dir7, ".guardrails", "prevention-rules", "pattern-rules.json"), JSON.stringify({
	rules: [{ rule_id: "PREVENT-XI-001", enabled: true, pattern: "for .* in &.*\\{", severity: "error", file_glob: ["*.rs"], message: "overlay only", suggestion: "-" }],
}));
{
	const local = join(dir7, ".devgate", "scripts", "guardrails-scan.mjs");
	let res;
	try {
		const out = execFileSync("node", [local], { cwd: dir7, encoding: "utf-8", stdio: ["ignore", "pipe", "pipe"], env: { ...process.env, GUARDRAILS_RULES: join(dir7, ".guardrails", "prevention-rules", "pattern-rules.json") } });
		res = { code: 0, out: out ?? "", err: "" };
	} catch (e) {
		res = { code: e.status ?? 1, out: e.stdout ?? "", err: e.stderr ?? "" };
	}
	check("env override: overlay-only rule fires", res.code === 1 && res.err.includes("PREVENT-XI-001"));
	check("env override: bundled baseline NOT merged (030 silent)", !res.err.includes("PREVENT-030"));
}
cleanup(dir7);

// --- 8. Rust #[cfg(test)] blanking: blocking rules see production only ------
// MC2 incident (2026-09-09): an unwrap() inside a test module was indistinguishable
// from one in production handlers, so the api/db unwrap ban generated false
// positives at a 13:12 noise ratio and got on the way to being waived.
const dir8 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir8, {
	"api/handlers.rs": [
		"fn real() -> u32 {",
		"\tlet a = x.unwrap();",
		"\tlet b = y.expect(\"nope\");",
		"\ta + b",
		"}",
		"",
		"#[cfg(test)]",
		"mod tests {",
		"\tuse super::*;",
		"\t#[test]",
		"\tfn t() { let z = v.unwrap(); assert!(true); }",
		"}",
	].join("\n") + "\n",
});
mkdirSync(join(dir8, ".guardrails", "prevention-rules"), { recursive: true });
const rules8Path = join(dir8, ".guardrails", "prevention-rules", "pattern-rules.json");
writeFileSync(rules8Path, JSON.stringify({
	rules: [
		{ rule_id: "PREVENT-RS-UNWRAP", enabled: true, pattern: "\\.(unwrap|expect)\\s*\\(", severity: "error", file_glob: ["**/*.rs"], message: "unwrap in production", suggestion: "?" },
	],
}));
r = runScan(dir8, { rulesEnv: rules8Path });
check("cfg(test): production unwrap blocks (2 hits)", r.code === 1 && r.err.includes("api/handlers.rs:2") && r.err.includes("api/handlers.rs:3"));
check("cfg(test): unwrap inside test module is NOT reported", !r.err.includes("api/handlers.rs:11"));
check("cfg(test): exactly 2 violation(s), not 3", r.err.includes("2 violation(s)"));
cleanup(dir8);

// --- 8b. cfg(test) + #[allow(…)] before `mod tests {` — zero-brace attribute
// lines must not close the blanked region prematurely (radical-code REM-172:
// 18 false PREVENT-RAD-003 findings in crates/agents/src/model_resolve.rs,
// whose test module starts `#[cfg(test)]\n#[allow(clippy::…)]\nmod tests {`).
const dir8b = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir8b, {
	"agent/model_resolve.rs": [
		"fn prod() -> u32 { 1 }",
		"",
		"#[cfg(test)]",
		"#[allow(clippy::unwrap_used, clippy::expect_used, clippy::panic)]",
		"mod tests {",
		"\tuse super::*;",
		"\tstruct MockAvailability;",
		"\t#[test]",
		"\tfn t() { let z = v.unwrap(); assert!(true); }",
		"}",
	].join("\n") + "\n",
});
mkdirSync(join(dir8b, ".guardrails", "prevention-rules"), { recursive: true });
const rules8bPath = join(dir8b, ".guardrails", "prevention-rules", "pattern-rules.json");
writeFileSync(rules8bPath, JSON.stringify({
	rules: [
		{ rule_id: "PREVENT-RS-UNWRAP", enabled: true, pattern: "\\.(unwrap|expect)\\s*\\(", severity: "error", file_glob: ["**/*.rs"], message: "unwrap in production", suggestion: "?" },
		{ rule_id: "PREVENT-RS-MOCK", enabled: true, pattern: "\\bMock[A-Z]\\w*", severity: "error", file_glob: ["**/*.rs"], message: "mock in production", suggestion: "?" },
	],
}));
r = runScan(dir8b, { rulesEnv: rules8bPath });
check("8b: attribute between cfg(test) and mod does not reopen production", r.code === 0);
check("8b: no unwrap finding from the test module", !r.err.includes("model_resolve.rs:9"));
check("8b: no Mock finding from the test module", !r.err.includes("model_resolve.rs:7"));
cleanup(dir8b);

// The single-line opener (`#[cfg(test)] mod tests {`) and the out-of-line
// `mod tests;` declaration cases are pinned in
// tests/test_scanner_parsing_qualification.py — this suite is at the 600-line
// test hard limit and growing it here would break the gate it exists to serve.

// --- 9. whole test FILES: blocking rules skip, warnings still apply ----------
const dir9 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir9, {
	"tests/flows.rs": "fn it() { let z = v.unwrap(); } // TODO: flaky\n",
});
mkdirSync(join(dir9, ".guardrails", "prevention-rules"), { recursive: true });
const rules9Path = join(dir9, ".guardrails", "prevention-rules", "pattern-rules.json");
writeFileSync(rules9Path, JSON.stringify({
	rules: [
		{ rule_id: "PREVENT-RS-UNWRAP", enabled: true, pattern: "\\.(unwrap|expect)\\s*\\(", severity: "error", file_glob: ["**/*.rs"], message: "unwrap", suggestion: "-" },
		{ rule_id: "PREVENT-RS-TODO", enabled: true, pattern: "// TODO", severity: "warning", file_glob: ["**/*.rs"], message: "TODO", suggestion: "-" },
	],
}));
r = runScan(dir9, { rulesEnv: rules9Path });
check("test file: error rule silent", !r.err.includes("PREVENT-RS-UNWRAP"));
check("test file: warning rule still fires", r.err.includes("PREVENT-RS-TODO") && r.err.includes("1 warning(s)"));
check("test file: non-strict exit 0 (warning non-blocking)", r.code === 0);
cleanup(dir9);

// --- 9c. Rust sibling test-module FILES: crates use tests.rs / *_tests.rs ----
// (memory/cortex style: unit tests per module in <name>_tests.rs included via
// #[cfg(test)] mod tests; not inside a tests/ directory).
const dir9c = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir9c, {
	"src/memory/tests.rs": "fn it() { let z = v.unwrap(); } // TODO: flaky\n",
	"src/vector/rollout_tests.rs": "fn it2() { let y = v.unwrap(); } // TODO: slow\n",
});
mkdirSync(join(dir9c, ".guardrails", "prevention-rules"), { recursive: true });
const rules9cPath = join(dir9c, ".guardrails", "prevention-rules", "pattern-rules.json");
writeFileSync(rules9cPath, JSON.stringify({
	rules: [
		{ rule_id: "PREVENT-RS-UNWRAP", enabled: true, pattern: "\\.(unwrap|expect)\\s*\\(", severity: "error", file_glob: ["**/*.rs"], message: "unwrap", suggestion: "-" },
		{ rule_id: "PREVENT-RS-TODO", enabled: true, pattern: "// TODO", severity: "warning", file_glob: ["**/*.rs"], message: "TODO", suggestion: "-" },
	],
}));
r = runScan(dir9c, { rulesEnv: rules9cPath });
check("sibling tests.rs: error rule silent", !r.err.includes("PREVENT-RS-UNWRAP"));
check("sibling tests.rs: warnings still fire (2)", r.err.includes("2 warning(s)"));
cleanup(dir9c);

// --- 10. COMMITTED-ENV / COMMITTED-GENERATED via git index -------------------
// The walk misses files present in the index but deleted from the working
// tree; and local-but-untracked files must NOT fail the gate.
const dir10 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir10, {});
{
	execFileSync("git", ["init", "-q"], { cwd: dir10 });
	execFileSync("git", ["add", "go.mod"], { cwd: dir10 });
	writeFileSync(join(dir10, ".env"), "SECRET=committed\n");
	execFileSync("git", ["add", ".env"], { cwd: dir10 });
	writeFileSync(join(dir10, "local.env"), "SECRET=only-on-disk\n"); // never added
	mkdirSync(join(dir10, "__pycache__"), { recursive: true });
	writeFileSync(join(dir10, "__pycache__", "stale.pyc"), "x");
	execFileSync("git", ["add", "__pycache__/stale.pyc"], { cwd: dir10 });
	r = runScan(dir10);
	check("COMMITTED-ENV fires on tracked .env", r.code === 1 && r.err.includes("COMMITTED-ENV") && r.err.includes(".env"));
	check("COMMITTED-ENV ignores untracked file", !r.err.includes("local.env"));
	check("COMMITTED-GENERATED fires on tracked __pycache__", r.err.includes("COMMITTED-GENERATED"));
	// Non-git fixture dirs (tests 1–9) must skip the index checks entirely —
	// trackedFiles returns null; a crash or false COMMITTED-* there would have
	// failed those fixtures, which pass above.
}
cleanup(dir10);

// --- 10b. COMMITTED-ENV honors .guardrailsignore, EXCEPT bare .env -----------
const dir10b = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir10b, {});
{
	execFileSync("git", ["init", "-q"], { cwd: dir10b });
	execFileSync("git", ["add", "go.mod"], { cwd: dir10b });
	writeFileSync(join(dir10b, ".env"), "SECRET=real\n");
	writeFileSync(join(dir10b, ".env.testing"), "SECRET=fixture\n");
	writeFileSync(join(dir10b, ".guardrailsignore"), ".env.testing\n");
	execFileSync("git", ["add", ".env", ".env.testing", ".guardrailsignore"], { cwd: dir10b });
	r = runScan(dir10b);
	check("ignore: .env.testing not reported", !r.err.includes(".env.testing"));
	check("carve-out: bare .env still fires despite ignore entry", r.err.includes("COMMITTED-ENV .env"));
}
cleanup(dir10b);

// --- 11. --strict blocks on warnings -----------------------------------------
const dir11 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir11, {
	"pkg/t.py": "# TODO: something\nx = 1\n",
});
mkdirSync(join(dir11, ".guardrails", "prevention-rules"), { recursive: true });
const rules11Path = join(dir11, ".guardrails", "prevention-rules", "pattern-rules.json");
writeFileSync(rules11Path, JSON.stringify({
	rules: [
		{ rule_id: "PREVENT-TST-TODO", enabled: true, pattern: "# TODO", severity: "warning", scan_comments: true, file_glob: ["**/*.py"], message: "TODO", suggestion: "-" },
	],
}));
r = runScan(dir11, { rulesEnv: rules11Path });
const strict = runScan(dir11, { rulesEnv: rules11Path, strict: true });
check("warning alone: non-strict exit 0", r.code === 0 && r.err.includes("1 warning(s) (non-blocking)"));
check("warning alone: --strict exits 1", strict.code === 1 && strict.err.includes("blocking under --strict"));
cleanup(dir11);

// --- 12. guardrails-allow-file exempts a whole file; reason mandatory -------
// radcode shipped PREVENT-RAD-001..004 with FILE-scope annotations, but the
// framework scanner honored only the line-level form, so every annotated file
// was re-flagged on each sweep (92 false blocking findings on radcode alone).
// The declaration must sit in the header, carry a non-empty reason, and exempt
// only the rule it names.
const dir12 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
const lateTail = Array.from({ length: 21 }, (_, i) => `let v${i} = ${i};`).join("\n");
makeProject(dir12, {
	"app/annotated.ts": "// guardrails-allow-file PREVENT-TST-EXC: terminal output is the CLI contract\nconsole.log(userInput)\n",
	"app/no_reason.ts": "// guardrails-allow-file PREVENT-TST-EXC:\nconsole.log(userInput)\n",
	"app/other_rule.ts": "// guardrails-allow-file PREVENT-TST-OTHER: a different rule\nconsole.log(userInput)\n",
	"app/late.ts": `${lateTail}\n// guardrails-allow-file PREVENT-TST-EXC: declared past the header\nconsole.log(userInput)\n`,
});
mkdirSync(join(dir12, ".guardrails", "prevention-rules"), { recursive: true });
const rules12Path = join(dir12, ".guardrails", "prevention-rules", "pattern-rules.json");
writeFileSync(rules12Path, JSON.stringify({
	rules: [
		{ rule_id: "PREVENT-TST-EXC", enabled: true, pattern: "console\\.log", severity: "error", file_glob: ["**/*.ts"], message: "console.log in library", suggestion: "use a logger" },
	],
}));
r = runScan(dir12, { rulesEnv: rules12Path });
check("allow-file: header declaration exempts the whole file", !r.err.includes("annotated.ts"));
check("allow-file: empty reason is NOT an exemption", r.err.includes("no_reason.ts"));
check("allow-file: unrelated rule id does not exempt", r.err.includes("other_rule.ts"));
check("allow-file: declaration past the header does not exempt", r.err.includes("late.ts"));
check("allow-file: exactly 3 violations (reason/rule/position)", r.err.includes("3 violation(s)"));
cleanup(dir12);

// --- 14. Zig source is scanned, AND Zig rules fire --------------------------
// A Zig project's entire source tree was invisible to this gate: .zig was absent
// from SOURCE_EXTENSIONS, so the scan reported "clean" having evaluated nothing.
// Adding the extension alone is still not enough -- every rule is file_glob
// scoped and none named *.zig, so the walk would find files no rule can match.
// Both halves are asserted here: the extension is walked, and the rules fire.
const dir13 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir13, {
	"src/crashy.zig": "const std = @import(\"std\");\npub fn main() void {\n    const f = std.fs.cwd() catch unreachable;\n}\n",
	"src/clean.zig": "const std = @import(\"std\");\npub fn clean() void {}\n",
});
r = runScan(dir13);
check("zig: a catch unreachable violation blocks the scan", r.code === 1);
check("zig: finding names the rule and the file",
	r.err.includes("PREVENT-Z-001") && r.err.includes("crashy.zig"));
check("zig: a clean zig file is not reported", !r.err.includes("clean.zig"));
cleanup(dir13);

// --- 16. Zig comment lines are comments (the extension got its grammar) -----
// Found 2026-09-26 reviewing the Zig onboarding: .zig entered SOURCE_EXTENSIONS
// without entering isCommentLine's hard-coded extension lists, so the
// skip-comment-only-lines contract never applied to Zig. A `///` doc comment
// MENTIONING @panic or std.debug.print fired PREVENT-Z-004/005 as if it were
// code — noise that trains people to ignore the rule. Same root shape as the
// vacuous-gate bug: extension added, language semantics not. Assert both
// directions: a doc comment mentioning the pattern is silent, a real call
// still fires.
const dir16 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir16, {
	"src/documented.zig":
		"const std = @import(\"std\");\n\n" +
		"/// This helper used to call @panic() on a null, which is why it\n" +
		"/// returns an error now. It also used std.debug.print before.\n" +
		"pub fn tidy() !void {\n    return;\n}\n",
	"src/liveliteral.zig":
		"const std = @import(\"std\");\n" +
		"pub fn real() void {\n" +
		"    const f = std.fs.cwd() catch unreachable; // trailing note\n" +
		"}\n",
});
r = runScan(dir16);
check("zig comment: doc-comment mention of @panic/print is NOT reported",
	!r.err.includes("documented.zig"));
check("zig comment: live catch unreachable in the same run still fires",
	r.code === 1 && r.err.includes("PREVENT-Z-001") && r.err.includes("liveliteral.zig"));
cleanup(dir16);

// --- 15. ESM (.mjs/.cjs) source is scanned, AND rules fire ------------------
// Same class as section 14's Zig gap, discovered 2026-09-26: every first-party
// JS in DevGate itself is .mjs (8 tracked files), but SOURCE_EXTENSIONS listed
// only .js/.jsx/.ts/.tsx — so the pattern gate reported "clean" while
// evaluating NONE of the repo's own JavaScript. Probe before fixing: zero
// findings attributable to .mjs across the whole rule bundle. Both halves
// asserted like the Zig case: the extension is walked, and a rule fires.
const dir15 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir15, {
	"src/bad.mjs": "export const y = eval(userInput);\n",
	"src/bad.cjs": "module.exports = eval(what);\n",
	"src/good.mjs": "export const z = Number.parseFloat(x);\n",
});
mkdirSync(join(dir15, ".guardrails", "prevention-rules"), { recursive: true });
const rules15Path = join(dir15, ".guardrails", "prevention-rules", "pattern-rules.json");
writeFileSync(rules15Path, JSON.stringify({
	rules: [
		{ rule_id: "PREVENT-TST-MJS", enabled: true, pattern: "eval\\(", severity: "error", file_glob: ["*.mjs", "*.cjs"], message: "eval", suggestion: "-" },
	],
}));
r = runScan(dir15, { rulesEnv: rules15Path });
check("mjs: violation in .mjs file is reported", r.code === 1 && r.err.includes("bad.mjs"));
check("mjs: violation in .cjs file is reported", r.err.includes("bad.cjs"));
check("mjs: a clean .mjs file is not reported", !r.err.includes("good.mjs"));
cleanup(dir15);

// --- 17. HTML is a scanned source extension --------------------------------
// Found 2026-09-27 onboarding TheArchitectit/zombie-hero-match, whose entire
// game is ONE 1683-line index.html. `.html` was absent from SOURCE_EXTENSIONS,
// so the artifact -- all of it -- was never pattern-scanned while the gate
// reported "pattern scan clean". Same root shape as the `.zig` and `.sh` gaps
// and as the vacuous-green bug above: the scope list omitted the extension the
// project is written in, so a clean report carried no information.
//
// The comment-syntax half was already correct (isCommentLine has listed .html
// since before this change), so unlike `.zig` this is extension-only -- but
// both directions are asserted anyway, because "extension added, language
// semantics not" is exactly how the `.zig` fix went wrong the first time.
const dir17 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir17, {
	"src/page.html": "<html><body><script>const api_key = 'AKIAIOSFODNN7EXAMPLE1234';</script></body></html>\n",
	"src/comment.html": "<html>\n<body>\n<!-- this used to hold a hardcoded api_key = 'AKIAIOSFODNN7EXAMPLE1234' -->\n</body>\n</html>\n",
	"src/clean.html": "<html><body><p>nothing to see</p></body></html>\n",
});
r = runScan(dir17);
check("html: a violation in a .html file is reported", r.code === 1 && r.err.includes("page.html"));
check("html: a clean .html file is not reported", !r.err.includes("clean.html"));
// Full-line comment, not an inline trailing one: only full-line comments are
// skipped by contract, and an inline one on a code line is still a code line.
const htmlCommentReported = r.err.includes("comment.html");
check("html: a full-line HTML comment mentioning the pattern is NOT reported", !htmlCommentReported,
	htmlCommentReported ? "isCommentLine does not cover .html -- the .zig mistake" : "");
cleanup(dir17);

// --- 12b. exclude_glob applies even when the rule has no file_glob ----------
// ruleAppliesTo used to return true before reading exclude_glob when file_glob
// was empty, so a boundary exemption only worked on glob-scoped rules — and
// regression_check.py ignored exclude_glob entirely. Both scanners now honor
// the exemption for every rule shape (2026-10-27, postSeo.ts false positive).
const dir18 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir18, {
	"docs/notes.md": "see https://example.com for the spec\n",
	"src/app.ts": "export const url = \"https://example.com\";\n",
});
mkdirSync(join(dir18, ".guardrails", "prevention-rules"), { recursive: true });
writeFileSync(join(dir18, ".guardrails", "prevention-rules", "pattern-rules.json"), JSON.stringify({
	version: "1.0.0",
	rules: [{
		rule_id: "PREVENT-XI-BARE",
		name: "url literal",
		enabled: true,
		pattern: "https?://",
		severity: "error",
		exclude_glob: ["docs/*"],
		message: "url literal",
		suggestion: "-",
	}],
}));
r = runScan(dir18);
check("12b: exclude_glob silences the exempt path on an unscoped rule", !r.err.includes("docs/notes.md"));
check("12b: the same unscoped rule still fires outside the exemption", r.err.includes("src/app.ts"));
cleanup(dir18);

// --- 12c. the plural exclude_globs spelling is honored too (rad-gateway) ---
const dir18b = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir18b, { "docs/notes.md": "see https://example.com for the spec\n", "src/app.ts": "export const url = \"https://example.com\";\n" });
mkdirSync(join(dir18b, ".guardrails", "prevention-rules"), { recursive: true });
writeFileSync(join(dir18b, ".guardrails", "prevention-rules", "pattern-rules.json"), JSON.stringify({
	version: "1.0.0",
	rules: [{ rule_id: "PREVENT-XI-PLURAL", name: "url literal", enabled: true,
		pattern: "https?://", severity: "error", exclude_globs: ["docs/*"],
		message: "url literal", suggestion: "-" }],
}));
r = runScan(dir18b);
check("12c: exclude_globs silences the exempt path", !r.err.includes("docs/notes.md"));
check("12c: the rule still fires outside the exemption", r.err.includes("src/app.ts"));
cleanup(dir18b);

// --- 19. Shared test-fixture modules are test code --------------------------
// Measured 2026-10-27 (vbrainstorm acceptance tree): `invite-test-helpers.ts`
// holds a synthetic `new Request(`http://localhost…`)` route-fixture builder
// imported only by *.test.ts suites. The `*.test.ts` files' identical lines
// were exempt ("Error/critical rules do not apply to test code"), but the
// fixture module's name matched no test pattern, so PREVENT-029 (critical)
// hard-blocked correct test infrastructure. The JS/TS fixture-module naming
// (`*-test-helpers.*` / `*-test-utils.*`) is test code in both scanners.
const dir19 = mkdtempSync(join(tmpdir(), "devgate-scan-"));
makeProject(dir19, {
	"src/community/invite-test-helpers.ts":
		"export function api(path) {\n  return new Request(`http://localhost${path}`);\n}\n",
	"src/community/routes.ts":
		"export function api(path) {\n  return new Request(`http://localhost${path}`);\n}\n",
	"src/community/join-flow.test.ts":
		"export function api(path) {\n  return new Request(`http://localhost${path}`);\n}\n",
});
mkdirSync(join(dir19, ".guardrails", "prevention-rules"), { recursive: true });
writeFileSync(join(dir19, ".guardrails", "prevention-rules", "pattern-rules.json"), JSON.stringify({
	version: "1.0.0",
	rules: [{
		rule_id: "PREVENT-TST-NET",
		name: "no network calls in core modules",
		enabled: true,
		pattern: "(fetch\\(|https?://)",
		severity: "critical",
		file_glob: ["src/**/*.ts"],
		message: "Core modules should not make network calls at runtime",
		suggestion: "-",
	}],
}));
r = runScan(dir19);
check("19: a fixture module's synthetic Request is test code — silent", !r.err.includes("invite-test-helpers.ts"));
check("19: the same line in a *.test.ts file stays exempt", !r.err.includes("join-flow.test.ts"));
check("19: the same line in production code still blocks", r.err.includes("routes.ts"));
cleanup(dir19);

// --- 13. Python-side semantics agree: file_glob + allow + ignore -------------
// (game_regression.py is exercised by tests/test_game_regression.py,
//  gate_overlay.py by tests/test_gate_overlay.py)

console.log(failures === 0 ? "\nALL TESTS PASSED" : `\n${failures} TEST(S) FAILED`);
process.exit(failures === 0 ? 0 : 1);
