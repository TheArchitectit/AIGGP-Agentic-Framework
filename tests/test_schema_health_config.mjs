// Behavioral tests for schema-health-check.mjs project-overlay configuration
// (docs-and-data-truth-pass): the gate resolves its configuration from the
// project overlay — the spec-named <project>/.guardrails/schema-contract.json
// and the documented alias <project>/.guardrails/schema-health.json (one
// contract stated twice; disagreeing declarations FAIL closed). Consumers
// never edit the submodule. A half-configured gate (adapter without columns,
// or columns without an adapter) asserts nothing and must FAIL, not skip
// green.
//
// Run: node tests/test_schema_health_config.mjs
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = join(dirname(fileURLToPath(import.meta.url)), "..");
const gate = join(repoRoot, "scripts", "schema-health-check.mjs");
const ciWorkflow = join(repoRoot, ".github", "workflows", "ci.yml");

let failures = 0;
function check(name, cond, detail = "") {
	if (cond) console.log(`ok - ${name}`);
	else { failures++; console.error(`FAIL - ${name}${detail ? `: ${detail}` : ""}`); }
}

// node:sqlite is Node 22.5+; the CI test and self-gate jobs install Node 22.
// The cold-install skip path below needs the engine to LOAD first — on a
// runtime without it the gate correctly fails loud ("adapter not usable",
// exit 1) instead of skipping, so the assertion would measure the runtime,
// not the gate. Same honesty guard the Python suite uses (SQLITE_OK in
// tests/test_schema_health_exitcodes.py): skip the check loudly, never
// report it as passed.
let HAS_NODE_SQLITE = false;
try {
	await import("node:sqlite");
	HAS_NODE_SQLITE = true;
} catch { /* runtime cannot load it */ }

const workflowText = readFileSync(ciWorkflow, "utf8");
function jobNodeMajor(jobName) {
	const start = workflowText.indexOf(`  ${jobName}:`);
	if (start < 0) return null;
	const jobText = workflowText.slice(start).split(/\n  [A-Za-z0-9_-]+:\s*\n/, 2)[0];
	const version = jobText.match(/^\s+node-version:\s*["'](\d+)/m);
	return version ? Number(version[1]) : null;
}
const schemaCheckJobVersions = {
	tests: jobNodeMajor("tests"),
	selfGates: jobNodeMajor("self-gates"),
};
check("CI test and self-gate jobs provide Node 22 for node:sqlite",
	Object.values(schemaCheckJobVersions).every((major) => major !== null && major >= 22),
	JSON.stringify(schemaCheckJobVersions));

function runWith(cfg) {
	const tmp = mkdtempSync(join(tmpdir(), "dg-schema-"));
	mkdirSync(join(tmp, ".guardrails"), { recursive: true });
	if (cfg !== null) {
		writeFileSync(join(tmp, ".guardrails", "schema-health.json"),
			JSON.stringify(cfg));
	}
	const r = spawnSync(process.execPath, [gate], {
		encoding: "utf-8",
		env: { ...process.env, DEVGATE_PROJECT_ROOT: tmp },
	});
	rmSync(tmp, { recursive: true, force: true });
	return r;
}

// 1. No config: explicit skip. Exit 2, never 0 — a skip and a pass must not
//    share an exit code (deploy.sh dispatches on them; "skip is green" is the
//    silent-success shape this whole gate exists to refuse).
let r = runWith(null);
check("no config is a loud skip", r.status === 2, r.stdout + r.stderr);
check("skip names the config surface", /schema-health\.json/.test(r.stdout));

// 2. Adapter without columns: fail loud (would assert nothing).
r = runWith({ adapter: "sqlite", expected_columns: [] });
check("adapter without columns fails", r.status === 1, r.stdout + r.stderr);

// 3. Columns without adapter: fail loud.
r = runWith({ adapter: "none", expected_columns: [["t", "c", "T"]] });
check("columns without adapter fails", r.status === 1, r.stdout + r.stderr);

// 4. A config naming an adapter that does not exist: fail loud (a config
//    naming an unavailable adapter is an error, never a skip).
r = runWith({ adapter: "oracle", expected_columns: [["t", "c", "T"]] });
check("unknown adapter name fails", r.status === 1, r.stdout + r.stderr);

// 4b. Fully configured against a real engine with no database file: the
//     cold-install skip (exit 2), proving config alone selects the adapter
//     (no script edit needed) and a skip is never a pass.
if (HAS_NODE_SQLITE) {
	r = runWith({ adapter: "sqlite", expected_columns: [["t", "c", "T"]] });
	check("configured adapter with no db is a loud skip", r.status === 2,
		r.stdout + r.stderr);
} else {
	console.log("skip - configured-adapter cold-install path needs node:sqlite (absent in this runtime)");
}

// 5. Malformed config JSON: fail loud, not silently ignored.
{
	const tmp = mkdtempSync(join(tmpdir(), "dg-schema-"));
	mkdirSync(join(tmp, ".guardrails"), { recursive: true });
	writeFileSync(join(tmp, ".guardrails", "schema-health.json"), "{not json");
	const rr = spawnSync(process.execPath, [gate], {
		encoding: "utf-8",
		env: { ...process.env, DEVGATE_PROJECT_ROOT: tmp },
	});
	check("malformed config fails", rr.status === 1, rr.stdout + rr.stderr);
	rmSync(tmp, { recursive: true, force: true });
}

console.log(failures === 0 ? "\nALL TESTS PASSED" : `\n${failures} TEST(S) FAILED`);
process.exit(failures === 0 ? 0 : 1);
