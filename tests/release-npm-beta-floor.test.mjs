import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { betaFloorTarget, prereleaseBetaTarget } from "../scripts/release-npm-beta-floor.mjs";

const SCRIPT_URL = new URL("../scripts/release-npm-beta-floor.mjs", import.meta.url);
const SCRIPT = fileURLToPath(SCRIPT_URL);

for (const [label, beta, expected] of [
  ["missing", undefined, "2026.9.3"],
  ["older same-train prerelease", "2026.9.3-beta.1", "2026.9.3"],
  ["older final", "2026.9.1", "2026.9.3"],
  ["equal", "2026.9.3", undefined],
  ["newer next-train prerelease", "2026.9.4-beta.1", undefined],
]) {
  test(label, () => {
    const tags = Object.freeze({
      latest: "2026.9.3",
      beta,
      alpha: "2026.9.5-alpha.1",
      "extended-stable": "2026.8.33",
    });
    assert.equal(betaFloorTarget(tags), expected);
  });
}

test("compares prerelease identifiers numerically and ignores build metadata", () => {
  assert.equal(
    betaFloorTarget({ latest: "2026.9.3-beta.10", beta: "2026.9.3-beta.9" }),
    "2026.9.3-beta.10",
  );
  assert.equal(betaFloorTarget({ latest: "2026.9.3+one", beta: "2026.9.3+two" }), undefined);
});

test("rejects malformed versions and skips packages with no latest", () => {
  assert.throws(
    () => betaFloorTarget({ latest: "2026.9.3", beta: "broken" }),
    /Invalid npm version/,
  );
  assert.throws(
    () => betaFloorTarget({ latest: "2026.9.3", beta: "2026.9.3-beta.01" }),
    /Invalid npm prerelease/,
  );
  assert.equal(betaFloorTarget({ beta: "2026.9.4-beta.1" }), undefined);
});

// Fake npm on PATH: serves dist-tags from a JSON state file in the npm 11 object
// shape or the npm 12 one-element array shape, records every invocation, and
// mutates state on `dist-tag add` unless the package is listed as failing or stale,
// and can serve a fixed number of stale reads after a mutation before converging.
const FAKE_NPM = `#!/usr/bin/env node
const fs = require("node:fs");
const state = JSON.parse(fs.readFileSync(process.env.FAKE_NPM_STATE, "utf8"));
const args = process.argv.slice(2);
fs.appendFileSync(process.env.FAKE_NPM_CALLS, args.join(" ") + "\\n");
if (args[0] === "view" && args[2] === "dist-tags" && args.includes("--json")) {
  let tags = state.registry[args[1]];
  const stale = (state.stale || {})[args[1]];
  if (stale && stale.remaining > 0) {
    stale.remaining -= 1;
    fs.writeFileSync(process.env.FAKE_NPM_STATE, JSON.stringify(state));
    tags = stale.tags;
  }
  if (!tags) {
    process.stdout.write(JSON.stringify({ error: { code: "E404", summary: "Not Found" } }));
    process.exit(1);
  }
  process.stdout.write(JSON.stringify(state.shape === "array" ? [tags] : tags));
  process.exit(0);
}
if (args[0] === "view" && args[2] === "version" && args.includes("--json")) {
  const at = args[1].lastIndexOf("@");
  const name = args[1].slice(0, at);
  const version = args[1].slice(at + 1);
  if (!state.registry[name]) {
    process.stderr.write("npm error code E404\\n");
    process.exit(1);
  }
  if ((state.published?.[name] || []).includes(version)) process.stdout.write(JSON.stringify(version));
  process.exit(0);
}
if (args[0] === "dist-tag" && args[1] === "add" && args[3] === "beta") {
  const at = args[2].lastIndexOf("@");
  const name = args[2].slice(0, at);
  if ((state.failAdd || []).includes(name)) {
    process.stderr.write("npm error code E403\\n");
    process.exit(1);
  }
  if (!(state.staleReadback || []).includes(name)) {
    if (state.staleReads) {
      state.stale = { ...(state.stale || {}), [name]: { remaining: state.staleReads, tags: { ...state.registry[name] } } };
    }
    state.registry[name].beta = args[2].slice(at + 1);
    fs.writeFileSync(process.env.FAKE_NPM_STATE, JSON.stringify(state));
  }
  process.exit(0);
}
process.stderr.write("unexpected npm invocation\\n");
process.exit(2);
`;

// Official inventory fixture: a bundledDist:false plugin, a plugin without the
// bundledDist key, a deferred (bundledDist:true) plugin, a core-only extension,
// and a directory without a manifest.
const OFFICIAL_MANIFESTS = {
  alpha: {},
  bravo: { openclaw: { release: { publishToNpm: true } } },
  deferred: { openclaw: { release: { publishToNpm: true }, build: { bundledDist: true } } },
  internal: { openclaw: {} },
  "no-manifest": null,
};

// Core inventory fixture mirroring openclaw/openclaw's policy: a dependency-gated
// package, a publishToNpm package, one not marked for npm, and one without a manifest.
const CORE_POLICY = [
  { path: "packages/ai", name: "@openclaw/ai", dependency: "@openclaw/ai" },
  { path: "packages/gateway-protocol", name: "@openclaw/gateway-protocol" },
  { path: "packages/sdk", name: "@openclaw/sdk" },
  { path: "packages/removed", name: "@openclaw/removed" },
];
const CORE_MANIFESTS = {
  "gateway-protocol": { openclaw: { release: { publishToNpm: true } } },
  sdk: { private: true },
};

function runFloor({
  readRoster = false,
  registry,
  published,
  prerelease,
  shape = "object",
  failAdd,
  staleReadback,
  staleReads,
  manifests = OFFICIAL_MANIFESTS,
  rootDependencies = { "@openclaw/ai": "workspace:*" },
  corePolicy = CORE_POLICY,
}) {
  const root = mkdtempSync(join(tmpdir(), "beta-floor-"));
  try {
    const bin = join(root, "bin");
    mkdirSync(bin);
    writeFileSync(join(bin, "npm"), FAKE_NPM);
    chmodSync(join(bin, "npm"), 0o755);
    const source = join(root, "source");
    mkdirSync(join(source, "scripts", "lib"), { recursive: true });
    writeFileSync(
      join(source, "package.json"),
      JSON.stringify({ name: "openclaw", version: "2026.9.3", dependencies: rootDependencies }),
    );
    writeFileSync(
      join(source, "scripts", "lib", "npm-core-release-packages.json"),
      JSON.stringify(corePolicy),
    );
    for (const [name, manifest] of Object.entries(CORE_MANIFESTS)) {
      mkdirSync(join(source, "packages", name), { recursive: true });
      writeFileSync(
        join(source, "packages", name, "package.json"),
        JSON.stringify({ name: `@openclaw/${name}`, version: "2026.9.3", ...manifest }),
      );
    }
    for (const [name, extra] of Object.entries(manifests)) {
      const dir = join(source, "extensions", name);
      mkdirSync(dir, { recursive: true });
      if (extra === null) continue;
      writeFileSync(
        join(dir, "package.json"),
        JSON.stringify({
          name: `@openclaw/${name}`,
          version: "2026.9.3",
          openclaw: { release: { publishToNpm: true }, build: { bundledDist: false } },
          ...extra,
        }),
      );
    }
    const statePath = join(root, "state.json");
    writeFileSync(
      statePath,
      JSON.stringify({ registry, published, shape, failAdd, staleReadback, staleReads }),
    );
    const callsPath = join(root, "calls.log");
    writeFileSync(callsPath, "");
    const result = { code: 0, stdout: "", stderr: "" };
    try {
      const args = readRoster
        ? [
            "--input-type=module",
            "--eval",
            `import { readNpmBetaFloorRoster } from ${JSON.stringify(SCRIPT_URL.href)};
             console.log(JSON.stringify(readNpmBetaFloorRoster(process.argv[1])));`,
            source,
          ]
        : [SCRIPT, source, ...(prerelease ? ["--prerelease", prerelease] : [])];
      result.stdout = execFileSync(process.execPath, args, {
        encoding: "utf8",
        stdio: ["ignore", "pipe", "pipe"],
        env: {
          ...process.env,
          PATH: [bin, dirname(process.execPath), process.env.PATH].join(delimiter),
          FAKE_NPM_STATE: statePath,
          FAKE_NPM_CALLS: callsPath,
        },
      });
    } catch (error) {
      Object.assign(result, { code: error.status, stdout: error.stdout, stderr: error.stderr });
    }
    result.registry = JSON.parse(readFileSync(statePath, "utf8")).registry;
    result.calls = readFileSync(callsPath, "utf8").trim().split("\n").filter(Boolean);
    return result;
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

test("imports the exact beta-floor roster without reading or writing npm", () => {
  const result = runFloor({ readRoster: true, registry: {} });
  assert.equal(result.code, 0, result.stderr);
  assert.deepEqual(result.calls, []);
  assert.deepEqual(JSON.parse(result.stdout), [
    "@openclaw/ai",
    "@openclaw/alpha",
    "@openclaw/bravo",
    "@openclaw/gateway-protocol",
    "openclaw",
  ]);
});

for (const shape of ["object", "array"]) {
  test(`advances only lagging betas across core and published plugins (npm ${shape} output)`, () => {
    const result = runFloor({
      shape,
      registry: {
        openclaw: { latest: "2026.9.3", beta: "2026.9.1" },
        "@openclaw/ai": { latest: "2026.9.3", beta: "2026.9.1" },
        "@openclaw/gateway-protocol": { latest: "2026.9.3" },
        "@openclaw/sdk": { latest: "2026.9.3", beta: "2026.9.1" },
        "@openclaw/alpha": { latest: "2026.9.3", beta: "2026.9.4-beta.1" },
      },
    });
    assert.equal(result.code, 0, result.stderr);
    assert.equal(result.registry.openclaw.beta, "2026.9.3");
    assert.equal(result.registry["@openclaw/ai"].beta, "2026.9.3");
    assert.equal(result.registry["@openclaw/gateway-protocol"].beta, "2026.9.3");
    assert.equal(result.registry["@openclaw/alpha"].beta, "2026.9.4-beta.1");
    assert.deepEqual(
      result.calls.filter((call) => call.startsWith("dist-tag ")),
      [
        "dist-tag add @openclaw/ai@2026.9.3 beta",
        "dist-tag add @openclaw/gateway-protocol@2026.9.3 beta",
        "dist-tag add openclaw@2026.9.3 beta",
      ],
    );
    assert.deepEqual(
      result.calls.filter((call) => /deferred|internal|no-manifest|sdk|removed/.test(call)),
      [],
    );
    for (const line of [
      "@openclaw/ai: beta 2026.9.1 -> 2026.9.3",
      "@openclaw/gateway-protocol: beta <missing> -> 2026.9.3",
      "@openclaw/alpha: beta=2026.9.4-beta.1 >= latest=2026.9.3; unchanged",
      "@openclaw/bravo: no published latest; skipped",
      "openclaw: beta 2026.9.1 -> 2026.9.3",
    ]) {
      assert.match(
        result.stdout,
        new RegExp(`^${line.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}$`, "m"),
      );
    }
  });
}

test("skips a dependency-gated core package the root no longer depends on", () => {
  const result = runFloor({
    rootDependencies: {},
    registry: {
      openclaw: { latest: "2026.9.3", beta: "2026.9.3" },
      "@openclaw/ai": { latest: "2026.9.3", beta: "2026.9.1" },
    },
  });
  assert.equal(result.code, 0, result.stderr);
  assert.equal(result.registry["@openclaw/ai"].beta, "2026.9.1");
  assert.deepEqual(
    result.calls.filter((call) => call.includes("@openclaw/ai")),
    [],
  );
});

test("rejects an invalid core package policy before touching the registry", () => {
  for (const corePolicy of [[], [{ path: "../escape", name: "@openclaw/ai" }]]) {
    const result = runFloor({
      corePolicy,
      registry: { openclaw: { latest: "2026.9.3", beta: "2026.9.3" } },
    });
    assert.equal(result.code, 1);
    assert.match(result.stderr, /^Invalid core npm package policy\.$/m);
    assert.deepEqual(result.calls, []);
  }
});

test("keeps checking every package and reports all failures together", () => {
  const result = runFloor({
    failAdd: ["@openclaw/alpha"],
    registry: {
      openclaw: { beta: "2026.9.1" },
      "@openclaw/alpha": { latest: "2026.9.3", beta: "2026.9.1" },
    },
  });
  assert.equal(result.code, 1);
  assert.match(result.stderr, /^@openclaw\/alpha: /m);
  assert.match(result.stderr, /^openclaw: npm latest is missing\.$/m);
  assert.match(result.stdout, /^@openclaw\/bravo: no published latest; skipped$/m);
  assert.equal(result.registry["@openclaw/alpha"].beta, "2026.9.1");
});

test("waits for a lagging registry read to converge after the mutation", () => {
  const result = runFloor({
    staleReads: 2,
    registry: {
      openclaw: { latest: "2026.9.3", beta: "2026.9.1" },
      "@openclaw/alpha": { latest: "2026.9.3", beta: "2026.9.3" },
    },
  });
  assert.equal(result.code, 0, result.stderr);
  assert.equal(result.registry.openclaw.beta, "2026.9.3");
  assert.match(result.stdout, /^openclaw: beta 2026.9.1 -> 2026.9.3$/m);
  assert.equal(
    result.calls.filter((call) => call === "view openclaw dist-tags --json --prefer-online").length,
    4,
  );
});

test("fails when the registry does not converge after the mutation", () => {
  const result = runFloor({
    staleReadback: ["openclaw"],
    registry: {
      openclaw: { latest: "2026.9.3", beta: "2026.9.1" },
      "@openclaw/alpha": { latest: "2026.9.3", beta: "2026.9.3" },
    },
  });
  assert.equal(result.code, 1);
  assert.match(result.stderr, /^openclaw: beta floor did not converge after mutation\.$/m);
  assert.ok(result.calls.includes("dist-tag add openclaw@2026.9.3 beta"));
  assert.equal(
    result.calls.filter((call) => call === "view openclaw dist-tags --json --prefer-online").length,
    11,
  );
});

test("rejects an invalid publishable manifest before touching the registry", () => {
  const result = runFloor({
    manifests: { alpha: { private: true } },
    registry: { openclaw: { latest: "2026.9.3", beta: "2026.9.3" } },
  });
  assert.equal(result.code, 1);
  assert.match(result.stderr, /^Invalid publishable plugin manifest: alpha$/m);
  assert.deepEqual(result.calls, []);
});

test("rejects extended-stable versions on latest or beta before any tag write", () => {
  for (const packageName of ["openclaw", "@openclaw/alpha"]) {
    for (const channel of ["latest", "beta"]) {
      for (const version of ["2026.9.33", "2026.9.34", "2026.9.33-beta.1", "2026.9.100"]) {
        const tags = { latest: "2026.9.32", beta: "2026.9.32", [channel]: version };
        assert.throws(() => betaFloorTarget(tags), /patch below 33/);
        const result = runFloor({
          registry: {
            openclaw: { latest: "2026.9.32", beta: "2026.9.32" },
            [packageName]: tags,
          },
        });
        assert.equal(result.code, 1, `${packageName} ${channel} ${version}`);
        assert.match(result.stderr, /patch below 33/);
        assert.deepEqual(
          result.calls.filter((call) => call.startsWith("dist-tag ")),
          [],
        );
      }
    }
  }
  assert.equal(betaFloorTarget({ latest: "2026.9.32", beta: "2026.9.31" }), "2026.9.32");
  assert.equal(betaFloorTarget({ latest: "2026.9.32-1", beta: "2026.9.31" }), "2026.9.32-1");
});

test("prereleaseBetaTarget only moves beta forward to a prerelease newer than latest", () => {
  const tags = { latest: "2026.12.6", beta: "2026.12.6" };
  assert.equal(prereleaseBetaTarget(tags, "2026.12.9-beta.1"), "2026.12.9-beta.1");
  assert.equal(prereleaseBetaTarget({ latest: "2026.12.6" }, "2026.12.9-beta.1"), "2026.12.9-beta.1");
  assert.equal(prereleaseBetaTarget({}, "2026.12.9-beta.1"), "2026.12.9-beta.1");
  assert.equal(prereleaseBetaTarget({ ...tags, beta: "2026.12.9-beta.1" }, "2026.12.9-beta.1"), undefined);
  assert.equal(prereleaseBetaTarget({ ...tags, beta: "2026.12.9-beta.2" }, "2026.12.9-beta.1"), undefined);
  assert.throws(() => prereleaseBetaTarget(tags, "2026.12.6-beta.3"), /not newer than latest/);
  assert.throws(() => prereleaseBetaTarget({ latest: "2026.12.9" }, "2026.12.9-beta.1"), /not newer than latest/);
  assert.throws(() => prereleaseBetaTarget(tags, "2026.12.9"), /not a prerelease/);
  assert.throws(() => prereleaseBetaTarget(tags, "2026.12.33-beta.1"), /patch below 33/);
});

test("points beta at a prerelease across core and published plugins from the inventory", () => {
  const result = runFloor({
    prerelease: "2026.9.4-beta.1",
    registry: {
      openclaw: { latest: "2026.9.3", beta: "2026.9.3" },
      "@openclaw/ai": { latest: "2026.9.3", beta: "2026.9.4-beta.1" },
      "@openclaw/gateway-protocol": { latest: "2026.9.3", beta: "2026.9.4-beta.2" },
      "@openclaw/alpha": { latest: "2026.9.3", beta: "2026.9.3" },
      "@openclaw/bravo": { latest: "2026.9.3", beta: "2026.9.3" },
      "@openclaw/deferred": { latest: "2026.9.3", beta: "2026.9.3" },
    },
    published: {
      openclaw: ["2026.9.4-beta.1"],
      "@openclaw/ai": ["2026.9.4-beta.1"],
      "@openclaw/gateway-protocol": ["2026.9.4-beta.1", "2026.9.4-beta.2"],
      "@openclaw/alpha": ["2026.9.4-beta.1"],
      "@openclaw/deferred": ["2026.9.4-beta.1"],
    },
  });
  assert.equal(result.code, 0, result.stderr);
  assert.equal(result.registry.openclaw.beta, "2026.9.4-beta.1");
  assert.equal(result.registry["@openclaw/alpha"].beta, "2026.9.4-beta.1");
  assert.equal(result.registry["@openclaw/gateway-protocol"].beta, "2026.9.4-beta.2");
  assert.equal(result.registry["@openclaw/bravo"].beta, "2026.9.3");
  assert.equal(result.registry["@openclaw/deferred"].beta, "2026.9.3");
  assert.deepEqual(
    result.calls.filter((call) => call.startsWith("dist-tag ")),
    ["dist-tag add @openclaw/alpha@2026.9.4-beta.1 beta", "dist-tag add openclaw@2026.9.4-beta.1 beta"],
  );
  assert.ok(result.calls.every((call) => !/ latest$/.test(call)));
  for (const line of [
    "@openclaw/ai: beta=2026.9.4-beta.1 >= 2026.9.4-beta.1; unchanged",
    "@openclaw/alpha: beta 2026.9.3 -> 2026.9.4-beta.1",
    "@openclaw/bravo: 2026.9.4-beta.1 not published; skipped",
    "@openclaw/gateway-protocol: beta=2026.9.4-beta.2 >= 2026.9.4-beta.1; unchanged",
    "openclaw: beta 2026.9.3 -> 2026.9.4-beta.1",
  ]) {
    assert.match(result.stdout, new RegExp(`^${line.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}$`, "m"));
  }
});

test("fails the prerelease run when core is not published at that version", () => {
  const result = runFloor({
    prerelease: "2026.9.4-beta.1",
    registry: {
      openclaw: { latest: "2026.9.3", beta: "2026.9.3" },
      "@openclaw/alpha": { latest: "2026.9.3", beta: "2026.9.3" },
    },
    published: { "@openclaw/alpha": ["2026.9.4-beta.1"] },
  });
  assert.equal(result.code, 1);
  assert.match(result.stderr, /^openclaw: openclaw@2026\.9\.4-beta\.1 is not published\.$/m);
  assert.equal(result.registry["@openclaw/alpha"].beta, "2026.9.4-beta.1");
  assert.equal(result.registry.openclaw.beta, "2026.9.3");
});
