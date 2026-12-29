import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import assert from "node:assert/strict";
import { test } from "node:test";

const workflow = readFileSync(
  new URL("../.github/workflows/windows-store-publish.yml", import.meta.url),
  "utf8",
);
const job = (name) =>
  workflow.match(
    new RegExp(`^  ${name}:\\r?\\n[\\s\\S]*?(?=^  [a-z][a-z-]*:|$(?![\\s\\S]))`, "m"),
  )?.[0] ?? "";
const condition = (name) => {
  const block = job(name);
  const value =
    block.match(/^    if: >-\r?\n((?:      [^\r\n]*\r?\n)+)/m)?.[1] ??
    block.match(/^    if: (.*)$/m)?.[1];
  assert.ok(value, `Missing ${name} routing`);
  return value.replaceAll("needs.approve-production", "needs['approve-production']");
};

test("development skips manager approval; stable submission needs successful approval", () => {
  assert.match(job("approve-production"), /environment: microsoft-store-approval/);
  assert.match(job("publish"), /needs: \[source, approve-production\]/);
  assert.match(job("publish"), /name: \$\{\{ needs.source.outputs.environment \}\}/);
  for (const channel of ["development", "production"]) {
    for (const approval of ["success", "skipped", "failure", "cancelled"]) {
      for (const source of ["success", "failure"]) {
        const context = {
          fromJSON: JSON.parse,
          cancelled: () => false,
          needs: {
            source: { result: source, outputs: { source_json: JSON.stringify({ channel }) } },
            "approve-production": { result: approval },
          },
        };
        assert.equal(
          runInNewContext(condition("approve-production"), context),
          channel === "production",
        );
        assert.equal(
          runInNewContext(condition("publish"), context),
          source === "success" &&
            (approval === "success" || (channel === "development" && approval === "skipped")),
        );
      }
    }
  }
});

test("credential environments lose no OIDC identity; recovery retains separate manual approval", () => {
  const policy = JSON.parse(
    readFileSync(new URL("../config/windows-store-environments.json", import.meta.url)),
  );
  for (const product of ["gateway", "companion"]) {
    assert.deepEqual(policy[`microsoft-store-${product}`].reviewers, []);
    assert.equal(policy[`microsoft-store-${product}`].wait_timer, 0);
  }
  assert.deepEqual(policy["microsoft-store-approval"].reviewers, [{ type: "Team", id: 16590423 }]);
  const recovery = readFileSync(
    new URL("../.github/workflows/windows-store-flight-recovery.yml", import.meta.url),
    "utf8",
  );
  assert.match(recovery, /environment: microsoft-store-approval/);
  assert.match(recovery, /needs: approve-recovery/);
});
