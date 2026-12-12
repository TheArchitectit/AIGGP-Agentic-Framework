#!/usr/bin/env node
// Semantic/AST-based guardrails scanner.
// Currently supports TypeScript/JavaScript AST analysis via the TypeScript compiler API.
// Every other language's rule in semantic-rules.json ships enabled:false until
// its checker exists here — scripts/rules_check.py fails the hygiene gate when
// an enabled rule has no registered checker, so this header cannot again claim
// coverage the scanner does not have (rule-truth-01).
//
// SEMANTIC-001: detects Promise.then() chains that lack a .catch() handler.
// SEMANTIC-005: detects React useEffect effects with no dependency array, or
//               whose array omits values the callback reads.
//
// This scanner auto-detects the project root and scans TS/JS files there
// (not inside .devgate/ itself). If your project has no TypeScript/JavaScript,
// this script exits 0 with a "no matching files" message.
//
// Supports inline allow: // guardrails-allow <RULE-ID>: <reason>

import { readFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import {
	globMatch,
	lineHasAllow,
	loadIgnorePatterns,
	loadSkipDirs,
	mergeRuleOverlay,
	projectRootFor,
	readRulesFile,
	walk,
} from "./lib/gate_common.mjs";
import { CHECKER_IDS, makeCheckers } from "./lib/semantic-checkers.mjs";


// The uniform gate report (gate-report-01..03): the verdict becomes the
// digest-bound report line every gate prints.
//
// `query` is for the `--list-*` questions: those evaluate the
// scanner's OWN registry, not the project tree, so their report binds the
// scanner file and counts the checkers it enumerated. Before this split the
// `--list-checkers` query inherited `--subject-tree`, which hashed the whole
// project — 150,582 files / 2m37s on a Rust consumer with an 88 GB `target/`,
// far past rules_check.py's budget, so the hygiene gate reported "CANNOT
// VERIFY" on a scanner that was working perfectly. A query is O(1) and must
// stay O(1). In query mode the report line also goes to STDERR: stdout is the
// machine interface and must be parseable JSON alone (consumer report Bug 1).
function reportedExit(code, query = null) {
	// The report is best-effort: the ENFORCEMENT never depends on the
	// reporter (a fixture that copies the scanner without the reporter still
	// gets the gate's verdict — the report degrades to a note, never to a
	// different exit code).
	const here = dirname(fileURLToPath(import.meta.url));
	// The reporter lives BESIDE the scanner (scripts/gate_report.py in both
	// layouts); the old `..` aimed one level above the scanner dir, where no
	// reporter exists, and every run degraded to the note instead of the
	// report line (the census's five gates that bound no sha256, G8). The
	// `..` also masked a missing spawnSync import — the degrade path never
	// reached the call, so the ReferenceError stayed latent until the path
	// was fixed and the reporter was found.
	const reporter = join(here, "gate_report.py");
	if (!existsSync(reporter)) {
		console.error(`gate-report: unavailable (no ${reporter}) — the verdict stands without the report`);
		process.exit(code);
	}
	const result = code === 0 ? "OK" : code === 3 ? "NOT_RUN" : "FAIL";
	const subject = query
		? ["--subject-file", join(here, "semantic-scan.mjs"),
			"--checked", String(query.count), "--surfaces", query.surfaces]
		: ["--subject-tree"];
	const r = spawnSync("python3", [reporter,
		"--name", "semantic-scan", "--result", result, ...subject,
		"--standard", join(here, "semantic-scan.mjs")],
		{ stdio: query ? ["inherit", 2, 2] : "inherit" });
	process.exit(r.status ?? code);
}

const devgateRoot = join(dirname(fileURLToPath(import.meta.url)), "..");

// Project root by LAYOUT CONTRACT (scripts/lib/project-root.mjs). Same escape
// class run-tests.mjs had (marker walk-up settled on a sibling-repo parent);
// fixed in one shared source. tests/test_scanner_root_anchor.mjs locks it.
const root = projectRootFor(devgateRoot);

// Scope contract is DATA (fw-scope-01): .guardrails/scope.json, one loader.
const SKIP_DIRS = loadSkipDirs({ devgateRoot, projectRoot: root });

// Rule sources: DevGate's bundled baseline plus the PROJECT's .guardrails/
// overlay merged on top — same contract as guardrails-scan.mjs and
// gate_overlay.py (overlay wins on rule_id collision, new ids append). Until
// 2026-10-26 this scanner read ONLY the bundled file, so a project could not
// retune or disable a semantic rule from its overlay at all (the one gate the
// overlay contract could not reach). tests/test_semantic_scan.mjs locks it.
const bundledRulesPath = join(devgateRoot, ".guardrails", "prevention-rules", "semantic-rules.json");
const overlayRulesPath = join(root, ".guardrails", "prevention-rules", "semantic-rules.json");

function loadRules() {
	let rules = readRulesFile(bundledRulesPath);
	// In DevGate standalone the project root IS the devgate root — the
	// "overlay" is the same file; merging it with itself is a no-op, so skip.
	const overlay = resolve(overlayRulesPath) === resolve(bundledRulesPath) ? [] : readRulesFile(overlayRulesPath);
	if (overlay.length) {
		rules = mergeRuleOverlay(rules, overlay);
	}
	return rules;
}

const ignorePatterns = loadIgnorePatterns(root);

function rel(file) {
	return file.startsWith(root + "/") ? file.slice(root.length + 1) : file;
}

function isIgnored(file) {
	if (ignorePatterns.length === 0) return false;
	const r = rel(file);
	const base = file.split("/").pop();
	return ignorePatterns.some((pat) =>
		pat.endsWith("/")
			? r.startsWith(pat) || r === pat.slice(0, -1)
			: globMatch(pat, r) || globMatch(pat, base),
	);
}

function collectFiles() {
	// Shared walk (EACCES-safe, no symlinked dirs) with this scanner's accept set.
	// .mjs/.cjs are load-bearing here, not an afterthought: DevGate's own
	// first-party modules are .mjs (8 tracked files, zero .js/.ts), so a
	// walk without them reported "no files, skipped" over the whole repo.
	return walk(root, {
		skipDirs: SKIP_DIRS,
		accept: (name) =>
			(name.endsWith(".ts") || name.endsWith(".tsx") || name.endsWith(".js") ||
				name.endsWith(".jsx") || name.endsWith(".mjs") || name.endsWith(".cjs")) &&
			!name.endsWith(".d.ts") && !name.endsWith(".test.ts") && !name.endsWith(".spec.ts"),
		isIgnored,
	});
}

// spec: rule-truth-01, rule-truth-02
// The registry is the scanner's executable truth: rules_check.py compares
// semantic-rules.json's enabled ids against `--list-checkers` output, so an
// enabled rule with no checker fails hygiene instead of evaluating nothing.
// The implementations live in lib/semantic-checkers.mjs (which exports the
// STATIC id list the query answers from); this map binds them to the compiler
// API once it loads.
let CHECKERS = {};

function loadAllowLines(sourceText, ruleId) {
	// Shared reason-required matcher (FAIL-9231181d). Keeps the sourceLine →
	// reason map so callers can still honor an annotate-on-the-line-above.
	// (Scanner plumbing, not a checker: the checkers never see allow state.)
	const allowMap = new Map();
	const lines = sourceText.split("\n");
	for (let i = 0; i < lines.length; i++) {
		if (lineHasAllow(lines[i], ruleId)) allowMap.set(i + 1, lines[i]);
	}
	return allowMap;
}

// The TypeScript compiler API is only needed when the project actually has
// TS/JS files to parse. A static import would crash every Rust/Python/Go
// consumer that never runs `npm install typescript` — load it lazily instead.
let ts;

async function main() {
	if (process.argv.includes("--list-checkers")) {
		// The hygiene gate's question ("which rules actually execute here?")
		// answered by the scanner itself, not by grepping its source. This is
		// a QUERY (rule-truth-02): it binds the scanner's registry, never the
		// project tree, and stdout carries the JSON alone.
		const checkers = [...CHECKER_IDS].sort();
		console.log(JSON.stringify(checkers));
		reportedExit(0, {
			count: checkers.length,
			surfaces: `the checker registry (${checkers.length} registered)`,
		});
	}
	const files = collectFiles();
	if (files.length === 0) {
		console.log("GUARDRAILS: semantic scan skipped (no TypeScript/JavaScript files found in project).");
		reportedExit(0);
	}

	try {
		const mod = await import("typescript");
		ts = mod.default ?? mod;
	} catch {
		ts = null;
	}
	// typescript@7 ships as a CLI-only package (the compiler API moved off the
	// root export), so a bare `npm install typescript` loads fine but crashes
	// mid-scan with an opaque "Cannot read properties of undefined". Two honest
	// outcomes, never a silent pass: by default the gate FAILS with the
	// actionable pin ("you have TS/JS files but no parser" must not read as
	// "scan clean"); a project that knowingly cannot provide the parser sets
	// DEVGATE_SEMANTIC_REQUIRED=0 and gets an explicit SKIPPED line — the gate
	// list then says "skipped", not "green".
	if (!ts || typeof ts.createSourceFile !== "function" || !ts.ScriptTarget) {
		if (process.env.DEVGATE_SEMANTIC_REQUIRED === "0") {
			console.log(`GUARDRAILS: semantic scan SKIPPED — counted ${files.length} TS/JS file(s), evaluated NONE: the typescript compiler API is unavailable (DEVGATE_SEMANTIC_REQUIRED=0). Install with: npm install --no-save typescript@5 to actually run this gate.`);
			reportedExit(0);
		}
		console.error(`GUARDRAILS: semantic scan found ${files.length} TS/JS file(s) but cannot load the typescript compiler API. The gate evaluated NOTHING — this is a tooling error, not a clean scan.`);
		console.error("Install it with: npm install --no-save typescript@5  (v7 dropped the root compiler API). To skip this gate explicitly instead, set DEVGATE_SEMANTIC_REQUIRED=0.");
		reportedExit(1);
	}

	CHECKERS = makeCheckers(ts);
	let totalViolations = 0;
	// Enabled AND registered: enabled-without-checker is rules_check.py's
	// failure (hygiene), while disabled rules are honest "not implemented yet".
	const activeRules = loadRules().filter((r) => r.enabled && CHECKERS[r.rule_id]);
	if (activeRules.length && existsSync(overlayRulesPath)
		&& resolve(overlayRulesPath) !== resolve(bundledRulesPath)) {
		console.log(`GUARDRAILS: ${activeRules.length} rule(s) in effect (bundled baseline + ${rel(overlayRulesPath)} overlay merged)`);
	}
	const activeIds = activeRules.map((r) => r.rule_id).join(", ");
	if (activeRules.length === 0) {
		console.log("GUARDRAILS: semantic scan clean (no enabled rule has a checker).");
		reportedExit(0);
	}

	for (const file of files) {
		const sourceText = readFileSync(file, "utf-8");
		const relFile = file.startsWith(root + "/") ? file.slice(root.length + 1) : file;
		const sourceFile = ts.createSourceFile(file, sourceText, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);

		for (const rule of activeRules) {
			const allowLines = loadAllowLines(sourceText, rule.rule_id);
			const violations = CHECKERS[rule.rule_id](sourceFile);

			const reportedLines = new Set();
			for (const v of violations) {
				if (reportedLines.has(v.line)) continue;
				const reason = allowLines.get(v.line) || allowLines.get(v.line - 1);
				if (reason) { reportedLines.add(v.line); continue; }
				reportedLines.add(v.line);
				console.error(`[GUARDRAILS][${rule.rule_id}] ${relFile}:${v.line} — ${v.message}. ${rule.suggestion || "Fix the code"}, or annotate with // guardrails-allow ${rule.rule_id}: <reason>`);
				totalViolations++;
			}
		}
	}

	if (totalViolations > 0) {
		console.error(`\nGUARDRAILS: ${totalViolations} semantic violation(s) found (${activeIds}).`);
		reportedExit(1);
	}
	console.log(`GUARDRAILS: semantic scan clean (${activeIds}).`);
}

// main() is async (lazy parser import) — route its rejections through the same
// error/exit contract the sync callers used to get from the try/catch.
main().then(() => reportedExit(0)).catch((e) => { console.error("semantic-scan error:", e.message); reportedExit(1); });
