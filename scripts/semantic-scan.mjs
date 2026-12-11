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


// The uniform gate report (gate-report-01..03): the verdict becomes the
// digest-bound report line every gate prints.
function reportedExit(code) {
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
	const r = spawnSync("python3", [reporter,
		"--name", "semantic-scan", "--result", result, "--subject-tree",
		"--standard", join(here, "semantic-scan.mjs")], { stdio: "inherit" });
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

function loadAllowLines(sourceText, ruleId) {
	// Shared reason-required matcher (FAIL-9231181d). Keeps the sourceLine →
	// reason map so callers can still honor an annotate-on-the-line-above.
	const allowMap = new Map();
	const lines = sourceText.split("\n");
	for (let i = 0; i < lines.length; i++) {
		if (lineHasAllow(lines[i], ruleId)) allowMap.set(i + 1, lines[i]);
	}
	return allowMap;
}

function isChainHandled(thenCall) {
	let current = thenCall;
	while (true) {
		const parent = current.parent;
		if (!parent) return false;
		if (ts.isPropertyAccessExpression(parent)) {
			const propName = parent.name.text;
			if (propName === "catch") return true;
			if (propName === "then" || propName === "finally") {
				const grand = parent.parent;
				if (grand && ts.isCallExpression(grand)) { current = grand; continue; }
				return false;
			}
			return false;
		}
		if (ts.isAwaitExpression(parent)) return true;
		if (ts.isParenthesizedExpression(parent)) { current = parent; continue; }
		return false;
	}
}

function findUnhandledThenCalls(sourceFile) {
	const violations = [];
	function visit(node) {
		if (ts.isCallExpression(node) && ts.isPropertyAccessExpression(node.expression)) {
			const propName = node.expression.name.text;
			if (propName === "then") {
				if (node.arguments.length >= 2) { ts.forEachChild(node, visit); return; }
				if (!isChainHandled(node)) {
					const lineNum = sourceFile.getLineAndCharacterOfPosition(node.getStart()).line + 1;
					violations.push({ line: lineNum, message: "Promise chain missing .catch() handler" });
				}
			}
		}
		ts.forEachChild(node, visit);
	}
	visit(sourceFile);
	return violations;
}

// --- SEMANTIC-005: useEffect missing dependencies ---------------------------
// Conservative where the AST is ambiguous: deps passed as a variable, a
// non-identifier element (`[...base]`, `[user.id]`), or a non-function
// callback stay SILENT instead of guessed — design Q1 ships this rule at
// warning severity with the guardrails-allow escape, and a hook lint that
// fires on code it cannot actually analyze is how a gate trains people to
// ignore it. Q1's known FP class — stable refs — is EXEMPTED (2026-12-10,
// OAP wave): useRef-declared bindings AND ref-typed declarations/parameters
// (RefObject/MutableRefObject/Ref) are identity-stable containers, and
// react-hooks/exhaustive-deps excludes refs by rule (listing one draws the
// "unnecessary dependency" warning), so demanding them contradicted React's
// own semantics. The class went systemic on OAP (41 findings, 38 of them
// refs) — per-site annotation was the Q1 remedy, but a scanner that flags
// what React forbids listing is a defect, not an accepted trade. A
// component-scope value that is NOT a ref (a per-render function, a prop)
// stays required (test 6).

// Values an effect reads without listing them: React, host globals, module
// plumbing, and state setters (useState/reducer setters are contract-stable).
// Module plumbing is BOTH the CJS names below AND, per file, every module-
// scope binding (ES imports and top-level declarations) — see
// moduleScopeNames(). Those are not reactive: react-hooks/exhaustive-deps
// rejects listing them ("Outer scope values like 'X' aren't valid
// dependencies because mutating them doesn't re-render the component"), so
// flagging their absence here forced dependency arrays no React lint accepts.
const EFFECT_GLOBALS = new Set([
	"React", "console", "window", "document", "navigator", "location",
	"localStorage", "sessionStorage", "fetch", "setTimeout", "clearTimeout",
	"setInterval", "clearInterval", "requestAnimationFrame", "cancelAnimationFrame",
	"Math", "JSON", "Date", "Number", "String", "Boolean", "Array", "Object",
	"Promise", "Error", "globalThis", "process", "require", "module", "exports",
	"undefined", "NaN", "Infinity",
	// ECMA-262 / web-platform built-ins: frozen globals like the ones above —
	// encodeURIComponent and friends tripped SEMANTIC-005 on vbrainstorm
	// 2026-10-27 (VerifyEmail.tsx), demanding a dependency the React lint
	// forbids. Same false-positive class as module plumbing.
	"encodeURI", "decodeURI", "encodeURIComponent", "decodeURIComponent",
	"atob", "btoa", "URL", "URLSearchParams", "TextEncoder", "TextDecoder",
	"AbortController", "AbortSignal", "structuredClone", "queueMicrotask",
	"performance", "crypto", "parseInt", "parseFloat", "isNaN", "isFinite",
	"MutationObserver", "IntersectionObserver", "ResizeObserver",
	// Media constructors of the same class: `new Audio()` / `new MediaMetadata()`
	// (AudioContext.tsx on vbrainstorm 2026-10-27) — frozen host builtins whose
	// listing is the "unnecessary dependency" warning above.
	"Audio", "MediaMetadata",
	// Event-source + notification + socket globals of the same class (OAP
	// 2026-12-10: useApprovals.tsx `new EventSource(...)`, alerts/index.tsx
	// Notification — host constructors frozen like MutationObserver above).
	"EventSource", "Notification", "WebSocket",
]);

const DECLARATION_KIND_NAMES = [
	"VariableDeclaration", "Parameter", "FunctionDeclaration", "ClassDeclaration",
	"FunctionExpression", "BindingElement",
];

// Resolved against ts.SyntaxKind at call time: `node.kind` is numeric, so a
// Set of strings would never match (it would read nested-arrow parameters as
// free references and flag them as missing dependencies).
function declarationNameOf(node) {
	const names = DECLARATION_KIND_NAMES;
	for (const n of names) {
		if (node.kind === ts.SyntaxKind[n]) return node.name;
	}
	return undefined;
}

// Every identifier a binding pattern introduces (`const {a, [b]: c} = …`).
// Binding TARGETS only: `{ apiBase: API_BASE }` binds API_BASE (the property
// key is a lookup name, not a binding), and `{ a = helper() }` binds a (the
// initializer's free names are reads of something else, not bindings). The
// SEMANTIC-005 audit cases C/D (2026-10-27) caught both leaking into the
// declared set and wrongly exempting component-locals of the same spelling.
function bindingIdentifiers(nameNode, out) {
	if (!nameNode) return;
	if (ts.isIdentifier(nameNode)) { out.add(nameNode.text); return; }
	if (ts.isBindingElement(nameNode)) { bindingIdentifiers(nameNode.name, out); return; }
	ts.forEachChild(nameNode, (c) => bindingIdentifiers(c, out));
}

// Identifiers the callback READS at RUNTIME, minus what it declares itself
// and minus property/key positions (`obj.prop` reads `obj`, never `prop`).
// Type-position identifiers (`e: MessageEvent`, `querySelector<HTMLIFrameElement>`)
// are erased at compile time — a callback never reads them — so they are not
// reads (demanding one produced another dependency the React lint forbids;
// caught on vbrainstorm 2026-10-27).
function freeIdentifiers(fn) {
	const declared = new Set();
	for (const p of fn.parameters) bindingIdentifiers(p.name, declared);
	function collect(node) {
		const name = declarationNameOf(node);
		if (name) bindingIdentifiers(name, declared);
		ts.forEachChild(node, collect);
	}
	collect(fn);

	function isTypePosition(node) {
		for (let n = node.parent; n && n !== fn; n = n.parent) {
			if (ts.isExpressionWithTypeArguments(n)) {
				// `class X extends Base` / `extends makeBase()` EVALUATES the
				// expression at runtime — only the `<T>` type arguments are
				// erased (audit cases I/L, 2026-10-27). ExpressionWithTypeArguments
				// is a TypeNode, so the plain check below would hide the read.
				if (n.typeArguments) {
					for (const t of n.typeArguments) {
						if (t === node || isAncestorOf(t, node)) return true;
					}
				}
				return false;
			}
			if (ts.isTypeNode(n)) return true;
		}
		return false;
	}
	function isAncestorOf(ancestor, node) {
		for (let p = node.parent; p; p = p.parent) if (p === ancestor) return true;
		return false;
	}

	const refs = new Set();
	function gather(node) {
		if (ts.isIdentifier(node)) {
			const parent = node.parent;
			const isDeclName = parent && declarationNameOf(parent) === node;
			const isProp = parent && ts.isPropertyAccessExpression(parent) && parent.name === node;
			const isKey = parent && ts.isPropertyAssignment(parent) && parent.name === node;
			if (!isDeclName && !isProp && !isKey && !isTypePosition(node)) refs.add(node.text);
			return;
		}
		ts.forEachChild(node, gather);
	}
	gather(fn);
	for (const name of [...refs]) {
		if (declared.has(name) || EFFECT_GLOBALS.has(name) || /^set[A-Z]/.test(name)) {
			refs.delete(name);
		}
	}
	return refs;
}

// Names bound at MODULE scope: ES import bindings plus top-level declarations
// (values and type declarations alike). These are the "module plumbing"
// EFFECT_GLOBALS can only spell for CJS — a module binding is never a valid
// React dependency (mutating it does not re-render), so
// react-hooks/exhaustive-deps rejects listing one ("Outer scope values like
// 'X' aren't valid dependencies") while this rule used to demand it. That
// contradiction — an array that cannot satisfy both gates — is what this
// exempts. Component-scope values (props, state, component-locals) are NOT
// module bindings and stay required; a component that shadows a module name
// is the rare residue this exemption leaves behind.
function moduleScopeNames(sourceFile) {
	const names = new Set();
	function declare(nameNode) { bindingIdentifiers(nameNode, names); }
	for (const stmt of sourceFile.statements) {
		if (ts.isImportDeclaration(stmt) && stmt.importClause) {
			const c = stmt.importClause;
			if (c.name) declare(c.name); // import X from …
			if (c.namedBindings) {
				if (ts.isNamespaceImport(c.namedBindings)) declare(c.namedBindings.name); // import * as ns
				else if (ts.isNamedImports(c.namedBindings)) {
					for (const el of c.namedBindings.elements) declare(el.name); // { a as b } binds b
				}
			}
			continue;
		}
		if (ts.isVariableStatement(stmt)) {
			for (const d of stmt.declarationList.declarations) declare(d.name);
			continue;
		}
		const n = declarationNameOf(stmt); // top-level function/class
		if (n) declare(n);
		// enum/interface/type-alias/namespace declarations carry .name —
		// except `declare global { … }`, whose `global` is a declaration-merging
		// marker, not a binding (audit case G, 2026-10-27: it wrongly exempted
		// a component-local named `global`).
		const isAmbientGlobal = ts.isModuleDeclaration(stmt) && stmt.name && ts.isIdentifier(stmt.name) && stmt.name.text === "global";
		if (stmt.name && ts.isIdentifier(stmt.name) && !isAmbientGlobal) names.add(stmt.name.text);
	}
	return names;
}

// Bindings that ARE identity-stable ref containers, per file:
//   1. `useRef(...)` initializations — `const xRef = useRef(...)`,
//      `React.useRef(...)` (type arguments included — they are erased).
//   2. Ref-TYPED declarations and parameters — `mountedRef: RefObject<T>`
//      (and MutableRefObject/Ref, bare or QualifiedName `React.RefObject`):
//      the extracted-hook pattern, where the caller's useRef result crosses
//      a hook boundary as a typed parameter. The type annotation is the
//      declaration-site signal; the container is the same stable identity.
// These are what react-hooks/exhaustive-deps excludes by rule — an effect
// reading `xRef.current` never needs `xRef` in the array, and listing it
// draws the "unnecessary dependency" warning. The exemption is the
// declaration site, not a name pattern: a component local merely NAMED
// `*Ref` that is neither a useRef result nor ref-typed stays required.
const REF_TYPE_NAMES = new Set(["RefObject", "MutableRefObject", "Ref"]);

function refBindingNames(sourceFile) {
	const names = new Set();
	const isUseRefInit = (init) => {
		if (!ts.isCallExpression(init)) return false;
		const callee = init.expression;
		return (ts.isIdentifier(callee) && callee.text === "useRef") ||
			(ts.isPropertyAccessExpression(callee) && callee.name.text === "useRef");
	};
	const isRefType = (decl) => {
		// VariableDeclaration and ParameterDeclaration carry the TypeNode
		// directly as `.type` (the TypeAnnotationNode wrapper is not in
		// between — `decl.typeAnnotation` reads undefined).
		if (!decl.type) return false;
		let tn = decl.type;
		if (ts.isTypeReferenceNode(tn)) tn = tn.typeName;
		if (ts.isQualifiedName(tn)) tn = tn.right; // React.RefObject
		return ts.isIdentifier(tn) && REF_TYPE_NAMES.has(tn.text);
	};
	function visit(node) {
		if (ts.isVariableDeclaration(node) && node.initializer &&
			isUseRefInit(node.initializer) && ts.isIdentifier(node.name)) {
			names.add(node.name.text);
		}
		if ((ts.isVariableDeclaration(node) || ts.isParameter(node)) &&
			isRefType(node) && ts.isIdentifier(node.name)) {
			names.add(node.name.text);
		}
		ts.forEachChild(node, visit);
	}
	visit(sourceFile);
	return names;
}

function findEffectMissingDeps(sourceFile) {
	const violations = [];
	const moduleScope = moduleScopeNames(sourceFile);
	const refBindings = refBindingNames(sourceFile);
	function lineOf(node) {
		return sourceFile.getLineAndCharacterOfPosition(node.getStart()).line + 1;
	}
	function analyze(call) {
		const cb = call.arguments[0];
		if (!cb || !(ts.isArrowFunction(cb) || ts.isFunctionExpression(cb))) return;
		const deps = call.arguments[1];
		if (!deps || (ts.isIdentifier(deps) && deps.text === "undefined")) {
			violations.push({
				line: lineOf(call),
				message: "useEffect has no dependency array — it re-runs after every render",
			});
			return;
		}
		if (!ts.isArrayLiteralExpression(deps)) return;
		if (deps.elements.some((e) => !ts.isIdentifier(e))) return;
		const provided = new Set(deps.elements.map((e) => e.text));
		const missing = [...freeIdentifiers(cb)]
			.filter((n) => !provided.has(n) && !moduleScope.has(n) && !refBindings.has(n))
			.sort();
		if (missing.length > 0) {
			violations.push({
				line: lineOf(call),
				message: `useEffect callback reads ${missing.join(", ")} but the dependency array omits ${missing.length === 1 ? "it" : "them"}`,
			});
		}
	}
	function visit(node) {
		if (ts.isCallExpression(node)) {
			const callee = node.expression;
			const isUseEffect =
				(ts.isIdentifier(callee) && callee.text === "useEffect") ||
				(ts.isPropertyAccessExpression(callee) && callee.name.text === "useEffect");
			if (isUseEffect) analyze(node);
		}
		ts.forEachChild(node, visit);
	}
	visit(sourceFile);
	return violations;
}

// The registry is the scanner's executable truth: rules_check.py compares
// semantic-rules.json's enabled ids against `--list-checkers` output, so an
// enabled rule with no checker fails hygiene instead of evaluating nothing.
const CHECKERS = {
	"SEMANTIC-001": findUnhandledThenCalls,
	"SEMANTIC-005": findEffectMissingDeps,
};

// The TypeScript compiler API is only needed when the project actually has
// TS/JS files to parse. A static import would crash every Rust/Python/Go
// consumer that never runs `npm install typescript` — load it lazily instead.
let ts;

async function main() {
	if (process.argv.includes("--list-checkers")) {
		// The hygiene gate's question ("which rules actually execute here?")
		// answered by the scanner itself, not by grepping its source.
		console.log(JSON.stringify(Object.keys(CHECKERS).sort()));
		reportedExit(0);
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
