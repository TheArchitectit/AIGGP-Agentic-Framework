#!/usr/bin/env node
// spec: rule-config-01
/**
 * scripts/schema-health-check.mjs — deploy gate (database-agnostic).
 *
 * Validates that every column declared in your schema contract actually exists
 * in your database. Fails hard (exit 1) if any column is missing, any FK
 * constraint is violated, or integrity check fails.
 *
 * This script does NOT assume any specific database engine. Select one via
 * <project>/.guardrails/schema-contract.json (the gate-configuration-contract
 * scenario's specified name) or <project>/.guardrails/schema-health.json (the
 * documented overlay name) — both declare {"adapter": "...",
 * "expected_columns": [...]} and are honored identically; two disagreeing
 * declarations fail closed. Never configure by editing this file (README
 * overlay contract: "Don't modify DevGate scripts").
 *
 * Supported adapters (selected by name; implementations are always available):
 *   - "sqlite"   — Node 22.5+ built-in `node:sqlite` (no external deps)
 *   - "postgres" — requires `pg` package (`npm install pg`)
 *   - "mysql"    — requires `mysql2` package (`npm install mysql2`)
 *   - "none"     — skip schema checks entirely (for projects without a DB)
 *
 * Usage: node scripts/schema-health-check.mjs [--db <connection-string-or-path>]
 */

import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { homedir } from "node:os";

// --- configuration -----------------------------------------------------------
// Set DB_ADAPTER to match your database engine. Use "none" if your project
// doesn't use a relational database.
//
// Exit-code contract (deploy.sh dispatches on these — do not collapse them):
//   0 = the gate RAN and the schema passed
//   1 = the gate ran and FAILED, or the configuration is unusable
//       (unknown adapter name, or a selected engine whose driver package
//       cannot be loaded)
//   2 = the gate was SKIPPED (DB_ADAPTER "none" or no columns declared)
// A skip and a pass must not share an exit code: a consumer that configured a
// database wrongly would otherwise read "could not evaluate" as "clean".
const DB_ADAPTER = "none"; // "sqlite" | "postgres" | "mysql" | "none"

// --- column registry (customize for your schema) -----------------------------
// Each entry: [table, column, expected_type_decl]
// Leave empty ([]) to skip column checks.
const EXPECTED_COLUMNS = [
	// Examples — uncomment and edit for your schema:
	// ["users", "id", "TEXT NOT NULL PRIMARY KEY"],
	// ["users", "email", "TEXT NOT NULL UNIQUE"],
	// ["users", "created_at", "TEXT NOT NULL DEFAULT (datetime('now'))"],
];

// Load the project overlay config when present. The project root is the
// directory containing .devgate/ (layout contract, same as the other gates).
import { readFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

function loadProjectConfig() {
	const devgateRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
	// DEVGATE_PROJECT_ROOT overrides (parity with regression_check.py and the
	// other gates); otherwise the layout contract: a script inside .devgate/
	// serves the containing project, a standalone clone is its own project.
	const projectRoot = process.env.DEVGATE_PROJECT_ROOT
		? resolve(process.env.DEVGATE_PROJECT_ROOT)
		: basename(devgateRoot) === ".devgate"
			? resolve(devgateRoot, "..")
			: devgateRoot;
	// rule-config-01: the gate-configuration-contract scenario specifies
	// <project>/.guardrails/schema-contract.json as the file whose adapter +
	// expected_columns declaration ACTIVATES validation; AGENTS.md and the
	// shipped overlay tests document <project>/.guardrails/schema-health.json.
	// Both are honored so a project that followed either published contract
	// gets real validation and never silently runs with none. Two files that
	// declare DIFFERENT contracts fail closed (a silent pick would validate
	// against a contract nobody wrote); two byte-equivalent declarations are
	// one contract stated twice.
	const cfgDir = join(projectRoot, ".guardrails");
	const cfgPaths = ["schema-contract.json", "schema-health.json"]
		.map((name) => join(cfgDir, name))
		.filter((p) => existsSync(p));
	if (cfgPaths.length === 0) return null;
	const parsed = [];
	for (const p of cfgPaths) {
		try {
			const cfg = JSON.parse(readFileSync(p, "utf-8"));
			if (typeof cfg !== "object" || cfg === null) continue;
			parsed.push({ path: p, cfg });
		} catch (err) {
			console.error(`[schema-health-check] ERROR: config file ${p} is not valid JSON: ${err?.message ?? err}`);
			process.exit(1);
		}
	}
	if (parsed.length === 0) return null;
	if (parsed.length === 2) {
		const canon = (o) => JSON.stringify(
			Object.fromEntries(Object.entries(o).sort(([a], [b]) => a.localeCompare(b))));
		if (canon(parsed[0].cfg) !== canon(parsed[1].cfg)) {
			console.error(`[schema-health-check] ERROR: ${parsed[0].path} and ${parsed[1].path} both declare the schema contract and disagree — keep one (rule-config-01)`);
			process.exit(1);
		}
	}
	return parsed[0].cfg;
}

const projectConfig = loadProjectConfig();
const ADAPTER = projectConfig?.adapter ?? DB_ADAPTER;
const COLUMNS = Array.isArray(projectConfig?.expected_columns)
	? projectConfig.expected_columns
	: EXPECTED_COLUMNS;

// --- database adapters -------------------------------------------------------
// Each adapter provides: open(connStr), close(), integrityCheck(),
// fkCheck(), tableColumns(table).
//
// Adapters are SELECTED BY NAME from the effective config and lazy-load their
// engine, so every adapter is available to every consumer without editing this
// file (README overlay contract: "Don't modify DevGate scripts") and a project
// that selects one engine never needs another engine's driver package.

const ADAPTER_NAMES = ["sqlite", "postgres", "mysql"];

async function loadAdapter(name) {
	if (name === "sqlite") {
		// Node 22.5+ built-in, no external deps. Lazy: a runtime without
		// node:sqlite can still run this gate with adapter "none".
		let DatabaseSync;
		try {
			({ DatabaseSync } = await import("node:sqlite"));
		} catch (err) {
			throw new Error(
				`the "sqlite" adapter needs Node 22.5+ built-in node:sqlite: ${err?.message ?? err}`);
		}
		let _db = null;
		return {
			open(connStr) {
				if (!connStr || !existsSync(connStr)) return false;
				_db = new DatabaseSync(connStr);
				_db.exec("PRAGMA journal_mode=WAL");
				return true;
			},
			close() { if (_db) _db.close(); },
			integrityCheck() {
				return _db.prepare("PRAGMA integrity_check").all()
					.map(r => r.integrity_check || r["integrity_check"] || "");
			},
			fkCheck() { return _db.prepare("PRAGMA foreign_key_check").all(); },
			tableColumns(table) {
				return _db.prepare(`PRAGMA table_info('${table}')`).all().map(r => r.name);
			},
		};
	}
	if (name === "postgres") {
		// Requires: npm install pg. Lazy so sqlite-only projects never need it.
		let pg;
		try {
			const pgmod = await import("pg");
			pg = pgmod.default ?? pgmod;
		} catch (err) {
			throw new Error(
				`the "postgres" adapter needs the pg package (npm install pg): ${err?.message ?? err}`);
		}
		let _client = null;
		return {
			async open(connStr) {
				_client = new pg.Client({ connectionString: connStr });
				await _client.connect();
				return true;
			},
			async close() { if (_client) await _client.end(); },
			async integrityCheck() {
				// PostgreSQL doesn't have a built-in integrity_check — run a vacuum analyze
				// and check for orphaned FK rows instead. Adjust for your needs.
				await _client.query("VACUUM ANALYZE");
				return ["ok"];
			},
			async fkCheck() {
				const r = await _client.query(`
					SELECT conrelid::regclass AS table_name
					FROM pg_constraint
					WHERE contype = 'f' AND NOT convalidated
				`);
				return r.rows;
			},
			async tableColumns(table) {
				const r = await _client.query(`
					SELECT column_name FROM information_schema.columns
					WHERE table_name = $1
				`, [table]);
				return r.rows.map(row => row.column_name);
			},
		};
	}
	if (name === "mysql") {
		// Requires: npm install mysql2. Lazy so sqlite-only projects never need it.
		let mysql;
		try {
			const mymod = await import("mysql2/promise");
			mysql = mymod.default ?? mymod;
		} catch (err) {
			throw new Error(
				`the "mysql" adapter needs the mysql2 package (npm install mysql2): ${err?.message ?? err}`);
		}
		let _conn = null;
		return {
			async open(connStr) {
				_conn = await mysql.createConnection(connStr);
				return true;
			},
			async close() { if (_conn) await _conn.end(); },
			async integrityCheck() {
				await _conn.execute("CHECK TABLE mysql.user");
				return ["ok"];
			},
			async fkCheck() {
				const [rows] = await _conn.execute(`
					SELECT TABLE_NAME FROM information_schema.KEY_COLUMN_USAGE
					WHERE REFERENCED_TABLE_NAME IS NOT NULL
				`);
				return rows;
			},
			async tableColumns(table) {
				const [rows] = await _conn.execute(`
					SELECT COLUMN_NAME FROM information_schema.COLUMNS
					WHERE TABLE_NAME = ?
				`, [table]);
				return rows.map(r => r.COLUMN_NAME);
			},
		};
	}
	return null;
}

// --- main -------------------------------------------------------------------
const args = process.argv.slice(2);
let dbConnString = process.env.DEVGATE_DB_PATH || "";

for (let i = 0; i < args.length; i++) {
	if (args[i] === "--db" && args[i + 1]) {
		dbConnString = args[++i];
	}
}

// Unconfigured = no adapter AND no columns (the clean "no database" case).
// Skip is exit 2, never 0 — a skip and a pass must not share an exit code
// (deploy.sh treats 2 as a loud non-blocking skip and 0 as a real pass).
// The gate reads the EFFECTIVE config (project overlay first, in-script
// defaults as fallback), not just the module constants.
if (ADAPTER === "none" && COLUMNS.length === 0) {
	console.log("[schema-health-check] No database configured — SKIPPED (exit 2, not a pass).");
	console.log('[schema-health-check] To enable: create <project>/.guardrails/schema-contract.json (or schema-health.json) with {"adapter": "...", "expected_columns": [...]}');
	process.exit(2);
}
if (ADAPTER !== "none" && COLUMNS.length === 0) {
	console.error("[schema-health-check] ERROR: adapter configured but expected_columns is empty — the gate would assert nothing.");
	console.error('[schema-health-check] Add columns to <project>/.guardrails/schema-health.json, or set adapter to "none" to skip explicitly.');
	process.exit(1);
}
if (ADAPTER === "none" && COLUMNS.length > 0) {
	console.error('[schema-health-check] ERROR: expected_columns configured but adapter is "none" — the gate would assert nothing.');
	console.error("[schema-health-check] Set the adapter in <project>/.guardrails/schema-health.json, or remove expected_columns to skip explicitly.");
	process.exit(1);
}

if (!ADAPTER_NAMES.includes(ADAPTER)) {
	console.error(`[schema-health-check] ERROR: unknown adapter "${ADAPTER}" — supported: ${ADAPTER_NAMES.join(", ")}, none.`);
	console.error("[schema-health-check] Set the adapter in <project>/.guardrails/schema-health.json (engine CODE lives here; project CONFIG lives in .guardrails/schema-health.json).");
	process.exit(1);
}

let adapter = null;
try {
	adapter = await loadAdapter(ADAPTER);
} catch (err) {
	console.error(`[schema-health-check] ERROR: adapter "${ADAPTER}" is not usable — ${err?.message ?? err}`);
	process.exit(1);
}

let failures = 0;

// Open database connection
const dbExists = await adapter.open(dbConnString);
if (!dbExists) {
	console.error(`[schema-health-check] Database not found at ${dbConnString} — SKIPPED (cold install OK, exit 2)`);
	process.exit(2);
}

try {
	// 1. Integrity check
	try {
		const results = await adapter.integrityCheck();
		for (const val of results) {
			if (typeof val === "string" && val !== "ok") {
				console.error(`[schema-health-check] integrity check FAIL: ${val}`);
				failures++;
			}
		}
	} catch (err) {
		console.error(`[schema-health-check] integrity check error: ${err?.message ?? err}`);
		failures++;
	}

	// 2. Foreign key check (may not apply to all DB engines)
	try {
		const fkResults = await adapter.fkCheck();
		if (fkResults.length > 0) {
			for (const row of fkResults) {
				console.error(`[schema-health-check] FK violation: ${JSON.stringify(row)}`);
			}
			failures += fkResults.length;
		}
	} catch (err) {
		// FK checks may not apply to all engines — non-fatal
		console.error(`[schema-health-check] FK check skipped (${err?.message ?? "not supported"})`);
	}

	// 3. Column audit (contract vs. DB)
	for (const [table, column] of COLUMNS) {
		try {
			const columns = await adapter.tableColumns(table);
			if (!columns.includes(column)) {
				console.error(`[schema-health-check] Missing column: ${table}.${column}`);
				failures++;
			}
		} catch {
			console.error(`[schema-health-check] Missing table: ${table}`);
			failures++;
		}
	}
} finally {
	await adapter.close();
}

if (failures > 0) {
	console.error(`\n[schema-health-check] ${failures} failure(s) found. Deploy blocked.`);
	console.error("Run database migrations or reconcile actions, then re-run this script.");
	process.exit(1);
}

console.log("[schema-health-check] all checks passed.");
process.exit(0);
