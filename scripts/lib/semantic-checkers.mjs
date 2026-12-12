// // spec: rule-truth-02
// The semantic rule registry and its checker implementations.
//
// Split out of semantic-scan.mjs (267 -> over the 500-line hard limit once the
// --list-checkers query landed): the SCANNER walks, parses and reports; the
// CHECKERS decide. `makeCheckers(ts)` binds them to the loaded compiler API, and
// `CHECKER_IDS` is the static registry the `--list-checkers` query answers from
// without walking the tree or loading the parser (rule-truth-02) — the query is
// the scanner's executable truth for rules_check.py's enabled-implies-enforced
// gate, so it must never depend on what the project contains.
export const CHECKER_IDS = ["SEMANTIC-001", "SEMANTIC-005"];

export function makeCheckers(ts) {
	return {
		"SEMANTIC-001": (sourceFile) => findUnhandledThenCalls(ts, sourceFile),
		"SEMANTIC-005": (sourceFile) => findEffectMissingDeps(ts, sourceFile),
	};
}

function isChainHandled(ts, thenCall) {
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

function findUnhandledThenCalls(ts, sourceFile) {
	const violations = [];
	function visit(node) {
		if (ts.isCallExpression(node) && ts.isPropertyAccessExpression(node.expression)) {
			const propName = node.expression.name.text;
			if (propName === "then") {
				if (node.arguments.length >= 2) { ts.forEachChild(node, visit); return; }
				if (!isChainHandled(ts, node)) {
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
// moduleScopeNames. Those are not reactive: react-hooks/exhaustive-deps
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
function declarationNameOf(ts, node) {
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
function bindingIdentifiers(ts, nameNode, out) {
	if (!nameNode) return;
	if (ts.isIdentifier(nameNode)) { out.add(nameNode.text); return; }
	if (ts.isBindingElement(nameNode)) { bindingIdentifiers(ts, nameNode.name, out); return; }
	ts.forEachChild(nameNode, (c) => bindingIdentifiers(ts, c, out));
}

// Identifiers the callback READS at RUNTIME, minus what it declares itself
// and minus property/key positions (`obj.prop` reads `obj`, never `prop`).
// Type-position identifiers (`e: MessageEvent`, `querySelector<HTMLIFrameElement>`)
// are erased at compile time — a callback never reads them — so they are not
// reads (demanding one produced another dependency the React lint forbids;
// caught on vbrainstorm 2026-10-27).
function freeIdentifiers(ts, fn) {
	const declared = new Set();
	for (const p of fn.parameters) bindingIdentifiers(ts, p.name, declared);
	function collect(node) {
		const name = declarationNameOf(ts, node);
		if (name) bindingIdentifiers(ts, name, declared);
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
			const isDeclName = parent && declarationNameOf(ts, parent) === node;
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
function moduleScopeNames(ts, sourceFile) {
	const names = new Set();
	function declare(nameNode) { bindingIdentifiers(ts, nameNode, names); }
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
		const n = declarationNameOf(ts, stmt); // top-level function/class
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

function refBindingNames(ts, sourceFile) {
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

function findEffectMissingDeps(ts, sourceFile) {
	const violations = [];
	const moduleScope = moduleScopeNames(ts, sourceFile);
	const refBindings = refBindingNames(ts, sourceFile);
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
		const missing = [...freeIdentifiers(ts, cb)]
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
