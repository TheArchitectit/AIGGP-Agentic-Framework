import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

const workflow = readFileSync(new URL("../.github/workflows/ci.yml", import.meta.url), "utf8");
const REPO = new URL("..", import.meta.url).pathname;

// The step's shell, as written. A gate step is either an inline `run: |` block
// or a `run: <command>` scalar naming a shipped lane script (the 2026-12-10
// "every gate is a script" extraction). The old reader searched forward for
// the next `run: |` block, so once runner-non-vacuity became a lane scalar the
// reader silently returned the FOLLOWING step's body (the checksums block) —
// and this control only survived because the per-file runner step was skipped
// behind an earlier red.
function stepCommand(id) {
	const lines = workflow.split(/\r?\n/);
	const step = lines.indexOf(`        id: ${id}`);
	assert.ok(step >= 0, `missing workflow step ${id}`);
	for (let i = step + 1; i < lines.length; i++) {
		const line = lines[i];
		if (/^      - /.test(line) || /^    [a-z]/.test(line) || /^  [a-z]/.test(line)) {
			break;  // the next step (or job key) — this step has no run:
		}
		if (line === "        run: |") {
			const block = [];
			for (let j = i + 1; j < lines.length && lines[j].startsWith("          "); j++) {
				block.push(lines[j].slice(10));
			}
			assert.ok(block.length > 0, `empty shell block for ${id}`);
			return { kind: "block", command: block.join("\n") };
		}
		if (line.startsWith("        run: ")) {
			return { kind: "scalar", command: line.slice("        run: ".length).trim() };
		}
	}
	assert.fail(`missing shell commands for ${id}`);
}

function shellStep(id) {
	const found = stepCommand(id);
	assert.equal(found.kind, "block", `step ${id} is not an inline shell block`);
	return found.command;
}

function laneStep(id) {
	const found = stepCommand(id);
	assert.equal(found.kind, "scalar", `step ${id} must run a shipped lane script`);
	const match = found.command.match(/^bash (scripts\/lane\/[\w-]+\.sh)$/);
	assert.ok(match, `step ${id} must run bash scripts/lane/<name>.sh, got: ${found.command}`);
	return join(REPO, match[1]);
}

const noBash = spawnSync("bash", ["--version"], { encoding: "utf8" }).status !== 0;

function runShell(commands, root, env) {
	return spawnSync("bash", ["-e", "-o", "pipefail", "-c", commands], {
		cwd: root,
		env: { ...process.env, ...env },
		encoding: "utf8",
	});
}

function checkedRunner(t, reportLine, exitCode) {
	const root = mkdtempSync(join(tmpdir(), "devgate-runner-report-"));
	t.after(() => rmSync(root, { recursive: true, force: true }));
	mkdirSync(join(root, "scripts"));
	const calls = join(root, "calls.txt");
	const output = join(root, "step-output.txt");
	writeFileSync(join(root, "scripts", "run-tests.mjs"), `
		import { appendFileSync } from "node:fs";
		appendFileSync(${JSON.stringify(calls)}, "called\\n");
		console.error(${JSON.stringify(reportLine)});
		process.exit(${exitCode});
	`);

	const first = runShell(shellStep("per_file_runner"), root, {
		RUNNER_TEMP: root,
		GITHUB_OUTPUT: output,
	});
	const report = existsSync(output) ? readFileSync(output, "utf8").trim().slice("report_path=".length) : "";
	const assertOnce = () => assert.equal(readFileSync(calls, "utf8"), "called\n");
	return {
		first,
		report,
		assertOnce,
		// the non-vacuity gate is a shipped lane script (gate-script-01): run
		// the real lane against this root, with the report it must judge.
		check: (path = report) => spawnSync("bash", [laneStep("runner_non_vacuity")], {
			cwd: root,
			env: { ...process.env, RUNNER_REPORT: path },
			encoding: "utf8",
		}),
	};
}

test("the CI report step accepts the successful runner's original output", { skip: noBash }, (t) => {
	const runner = checkedRunner(t, "TOTAL: 4 passed, 0 failed across 2 files in 1s", 0);
	assert.equal(runner.first.status, 0, runner.first.stderr);
	assert.ok(runner.report && existsSync(runner.report));
	const second = runner.check();
	assert.equal(second.status, 0, second.stderr);
	assert.match(second.stdout, /discovered 2 test file/);
	runner.assertOnce();
});

test("the CI report step rejects missing, malformed, and zero file counts", { skip: noBash }, (t) => {
	for (const report of ["unexpected report", "TOTAL: 0 passed, 0 failed across 0 files in 1s"]) {
		const runner = checkedRunner(t, report, 0);
		assert.equal(runner.first.status, 0);
		assert.equal(runner.check().status, 1);
		assert.equal(runner.check("").status, 1);
		assert.equal(runner.check(join(tmpdir(), "devgate-report-does-not-exist-1234")).status, 1);
		runner.assertOnce();
	}
});

test("the failing runner cannot publish a report even with a positive count", { skip: noBash }, (t) => {
	const runner = checkedRunner(t, "TOTAL: 1 passed, 0 failed across 1 files in 1s", 7);
	assert.equal(runner.first.status, 7);
	assert.equal(runner.report, "");
	assert.equal(runner.check().status, 1);
	runner.assertOnce();
});
