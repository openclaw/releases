# OpenClaw Releases

![OpenClaw Releases banner](docs/assets/readme-banner.jpg)

Release automation and evidence ledger for OpenClaw.

The source of truth stays in `openclaw/openclaw`:

- source code
- git tags
- GitHub releases
- npm publish workflow
- `appcast.xml` on `main`

This repo keeps release packaging, macOS publication support, npm dist-tag
maintenance, and durable release evidence separate from the product source repo.

## Workflows

- `.github/workflows/ci.yml` checks the repository scripts, runs workflow
  regression tests, and verifies package-manager setup plus cache/artifact round
  trips on Linux and macOS for pull requests and pushes to `main`. It uses a
  read-only repository token and temporary fixtures; it does not publish releases
  or update the evidence ledger.
- `.github/workflows/openclaw-macos-validate.yml` runs the release-blocking macOS
  Swift test lane for an existing OpenClaw tag.
- `.github/workflows/openclaw-macos-publish.yml` prepares and promotes signed
  macOS release artifacts for an existing OpenClaw tag.
- `.github/workflows/openclaw-npm-dist-tags.yml` promotes or syncs npm `latest`
  for OpenClaw and enforces the beta floor: after every successful `latest`
  mutation, on manual `sync_beta_to_stable` dispatch, and daily as a backstop,
  `beta` for `openclaw`, every published core package (such as `@openclaw/ai`,
  `@openclaw/gateway-client`, and `@openclaw/gateway-protocol`), and every
  published official plugin is advanced to at least its own `latest`; an equal
  or newer `beta` is preserved. The package inventory is read as data from
  `openclaw/openclaw` `main`: its core npm package policy
  (`scripts/lib/npm-core-release-packages.json`) and package manifests.
  Its manual `promote_extended_stable` mode promotes an already-published core version
  to `extended-stable`, without changing other selectors.
- `.github/workflows/openclaw-release-evidence.yml` records manually supplied
  release proof runs.
- `.github/workflows/windows-store-publish.yml` authorizes retained Gateway or
  Companion MSIX bundles and submits only after release-manager environment
  approval. Gateway supports production and its beta Development flight;
  Companion supports production and its alpha Development flight. See [Store publishing and administrator cutover](docs/windows-store-publishing.md).
- `.github/workflows/openclaw-release-evidence-from-full-validation.yml` ingests
  child runs from the public `Full Release Validation` workflow.

The macOS publish workflow builds from public `openclaw/openclaw` tags and uses
the public repo's packaging scripts. Real publish runs promote previously
prepared artifacts rather than rebuilding during the final upload step. Stable
appcasts must match the packaged app's version and build, release ZIP URL and
byte length, and contain a Sparkle signature before retention and promotion.
An existing seed feed alone is not valid release output. The preflight uses
`pnpm release:check` to build and validate package contents once before metadata
validation; native app packaging retains its own matching runtime build.

macOS CI, Swift validation, and packaging use the Apple Silicon `xcode-27`
runner and its default Xcode toolchain. Intel variants cross-compile and verify
their runtimes under Rosetta. The deployment target stays at macOS 15.0, matching
the public source package and app metadata.

Swift validation builds the selected source with `pnpm build:ci-artifacts` before
any native test invokes the CLI. The source-owned runtime artifact helper
verifies that build against the exact checkout SHA and prepares the CLI PATH
shim; the project-local runtime is warm too. The suite runs in three disjoint,
serial processes: ordinary default-profile tests, default-profile rendered Quick
Chat tests, and named-profile tests. Every partition runs even if another fails;
any failure prevents validation provenance and successful proof artifacts.

Tagged packagers keep their existing disk-image command interface. A scoped
adapter uses native macOS 27 folder-image creation for read-only APFS source
snapshots and writable staging images; other image operations stay with the
system tool. Snapshot immutability and final compressed artifacts are preserved.

Promotion attaches assets to the matching GitHub release whether it is still a
draft or already public. The core npm publisher flips it public.

Before promotion, the draft-aware exact-tag lookup retries a missing release or
HTTP 404 and 5xx responses up to six times, waiting 10, 20, 30, 45, and 60 seconds between attempts. Authentication
and other non-transient failures stop immediately; a successful response must
still match the requested tag before assets can be uploaded.

### Prepare a native macOS test app (not a release)

`openclaw-macos-test-build.yml` is a separate, manual, artifact-only path. A
release manager or Josh must approve **both this workflow's merge and each
`mac-release` run**, including its exact source commit and build version. It is
not dispatched by PRs or by another workflow. The existing main-only environment
policy remains intact; it currently has no required-reviewer gate, so approval
must precede dispatch. Both jobs enforce the trusted static `ALLOWED_ACTORS` list
against **both** `GITHUB_ACTOR` and `GITHUB_TRIGGERING_ACTOR`; anyone outside the
list is rejected, including on reruns. The list mirrors `release-managers-openclaw`
(`vincentkoc`, `steipete`, `joshavant`, `RomneyDa`, `Patrick-Erichsen`), plus the
explicitly authorized test operator `jalehman`. It must be updated through a
reviewed code change whenever team membership changes. There is no live team
lookup or additional token. Do not use this path for unreviewed contributor code.

Before candidate checkout and again in the signing job **before any signing secret
is materialized**, admission calls GitHub's canonical
`openclaw/openclaw/commits/{sha}/branches-where-head` endpoint with the workflow's
`contents: read` token (no signing/PAT secret). The exact SHA must currently head a
branch of `openclaw/openclaw` itself. Fork-only/PR-ref-only commits, missing heads,
malformed responses and API failures fail closed. This deliberately accepts only
current branch heads, not arbitrary historical ancestors: keep the reviewed
canonical branch pinned until signing completes; an advanced/deleted branch can
require a newly approved build. Branch membership is not a substitute for source
review or human run approval.

After that approval, choose **Actions → OpenClaw macOS Native Test Build → Run
workflow**, branch `main`, and supply:

- `source_sha`: the full, lowercase, 40-character current `openclaw/openclaw` branch-head commit.
- `version_override`: a numeric **CFBundleVersion**, strictly greater than the
  largest `sparkle:version` in the current stable `appcast.xml`. For example, if
  the feed's largest version is `2611000190`, choose `2611000191`. The workflow
  checks the live feed before building and again before signing; a missing,
  malformed or unreachable feed fails closed. Do not blindly copy this example.

The override uses the product packager's existing `APP_BUILD` setting. Sparkle
compares this build version, not `CFBundleShortVersionString`. The marketing and
private-runtime versions stay at the source package version: overriding
`APP_VERSION` alone would violate the packager's build-provenance check. This
keeps the clean selected source unmodified and prevents an immediate replacement
by the currently advertised stable app. Automatic updates remain enabled; a
future official feed build above the override can replace the test build.
**Restore normal updates immediately by quitting the test app and manually
installing the saved or current official stable app at the same path.** Do not
edit a signed app's plist or lower its build version in place.

The build job executes the reviewed source **without signing credentials**. It
regenerates the same revision's Rust bindings, rejects generated-source drift,
builds the macOS XCFramework, and packages with `OPENCLAW_IROH_NATIVE=1`,
`BUILD_CONFIG=release`, `BUILD_ARCHS=arm64` and `BUNDLE_ID=ai.openclaw.mac`.
The XCFramework contains both macOS slices; the app itself is arm64 only. The
complete private runtime and MLX helper remain required. The packager's ordinary
build/runtime checks run, but neither the release/npm validation entrypoints nor
the distribution packager are called. No SwiftPM or package-manager Actions cache
is restored or saved, so this path cannot write release caches.

A separate fresh runner in `mac-release` validates the archive paths, app source
and runtime metadata, and arm64 executable. It imports only the existing
Developer ID certificate, requiring exactly
`Developer ID Application: OpenClaw Foundation (FWJYW4S8P8)`. Signing uses the
product's native inventory/entitlement/signing owner pinned to
`0409efbc343c579f3d711f723811c58fa9497f05`, **not candidate-controlled scripts**.
It does not execute the candidate app or bundled runtime in the signing job.
The temporary certificate/keychain are removed and the original keychain search
list restored before upload; cleanup failure fails the job. Updating the trusted
signer pin requires review like any other credentialed workflow change.

Download `macos-native-test-<sha>-<build>-<run>-<attempt>` from that run. It contains
`OpenClaw-native-test.zip`, `SHA256SUMS`, `source-sha.txt` and `build-version.txt`.
Verify the zip with `shasum -a 256 -c SHA256SUMS`. This is a plain public Actions
artifact retained for **7 days**. The ad-hoc signing-input zip is also public and
expires after **1 day**; it is not the final installable test artifact. Failed-job
reruns consume the successful build's immutable artifact ID, even when the run
attempt changes. If that input has expired, rerun the full approved build rather
than substituting another run's artifact. No signing material is uploaded. Logs and artifacts must not contain personal data or
credentials.

This workflow has no tag input and never calls the publish workflow, npm release
checks, notarization/stapling, appcast generation or publication, GitHub Releases,
or an npm publisher. Code signing requests an Apple secure timestamp, but never
submits the app to Apple's notarization service. **The result is signed, not
notarized:** Gatekeeper may block a quarantined download until the human approves
it. Matching team, designated requirement, bundle ID and installation path is
necessary but does not itself prove Keychain/TCC continuity. Actual app startup,
permissions, native enrollment and cold restart remain a separate acceptance
window with a retained app backup and independent SSH rollback.

All existing release workflow and script steps remain unchanged by this path.
Local checks are the standard Python tests plus `actionlint`; a successful local
run does not prove the macOS build or certificate. The first real run remains
blocked on the release manager's approval and must be verified before installing.

### Promote a validated beta to npm latest

After the exact final release has passed stable/full validation, including soak
and blocking performance, promote its existing npm package from `beta` to
`latest`:

```bash
gh workflow run openclaw-npm-dist-tags.yml --repo openclaw/releases --ref main \
  -f mode=promote_beta_to_latest -f tag=vYYYY.M.PATCH
```

The operator must verify the successful validation evidence before dispatch.
This action checks the public Git tag, published npm version, and current `beta`
selector; it does not run or authenticate stable validation. Dispatch does not
waive failed checks, soak, or performance requirements. Follow the
[source repository release procedure](https://github.com/openclaw/openclaw/blob/main/docs/reference/RELEASING.md)
for qualification.

The target must be a final regular version with patch below `33`, optionally
with a correction suffix. A `-beta.N` version cannot be promoted with this
action; prepare and qualify its final release version first. Promotion reuses
the published package without rebuilding or republishing it. After `latest`
changes, the beta-floor job runs for core packages and official plugins, preserving any
newer beta.

For selector recovery after qualification, `mode=sync_stable_dist_tags` accepts
an exact already-published final version without requiring `beta` to point at it.
The same operator validation prerequisite applies. Neither mode changes the
source repository's validation policy or restores publication waivers.

### Promote a version to npm extended-stable

In **Actions → OpenClaw NPM Dist-Tag Operations → Run workflow**, choose
branch `main`, mode `promote_extended_stable`, and the exact public release tag.
Replace `vYYYY.M.PATCH` below with that tag:

```bash
gh workflow run openclaw-npm-dist-tags.yml --repo openclaw/releases --ref main \
  -f mode=promote_extended_stable -f tag=vYYYY.M.PATCH
```

The action verifies that the Git tag exists in `openclaw/openclaw` and that the
exact `openclaw` version is already published on the public npm registry. It
supports both newer and older published extended-stable final versions with patch
`33` or higher and no suffix. Extended-stable fixes increment the patch (`33`,
`34`, `35`, and so on); they do not use correction suffixes. Regular stable/beta
promotion and sync reject patch `33` or higher, including the scheduled beta floor.
Choosing an older version performs a rollback through the same promotion action. Prereleases and floating selectors are rejected; new-publication
eligibility rules do not apply to an already-published target; the channel/patch
boundary still applies.

It uses this repository's existing `NPM_TOKEN`, writes only
`openclaw@<version>`'s `extended-stable` dist-tag, and records the previous and
requested versions in the run summary. An already-correct selector is a no-op.
Readback retries allow five minutes of wait time; the write is never retried
automatically. If the write is unconfirmed or readback fails, inspect the actual
registry state before another dispatch—do not republish the package.

This does **not** change npm `latest`, `beta`, plugin selectors, Git tags,
GitHub Releases, or Docker images. It does not invoke the beta-floor job. Docker
channel promotion remains the separate `docker-channel-promote.yml` workflow in
`openclaw/openclaw`. Normal workflow dispatch permissions and the main-only
execution guard apply; no new publication or credentials are required.

### Prepare signed macOS artifacts before tagging

After freezing the final signed source commit on `release/YYYY.M.PATCH`, start
signing/notarization and Swift validation concurrently from this repository's
trusted `main`. Neither run creates a tag or publishes assets:

```bash
gh workflow run openclaw-macos-publish.yml --repo openclaw/releases --ref main \
  -f tag=vYYYY.M.PATCH -f pretag_source_sha=<exact-signed-final-source-sha> \
  -f preflight_only=true -f smoke_test_only=false \
  -f public_release_branch=release/YYYY.M.PATCH
gh workflow run openclaw-macos-validate.yml --repo openclaw/releases --ref main \
  -f tag=vYYYY.M.PATCH -f pretag_source_sha=<exact-signed-final-source-sha>
```

Pretag preparation supports stable versions. It requires the exact canonical
release branch head, valid GitHub commit signature verification, and matching
package identity before checking out or executing public source. It rejects
`source_ref`, smoke mode, notarization recovery, and publication. A tag created
while the run queues must point at the same commit. Normal tagged recovery and
promotion keep their existing provenance checks.

The app embeds its real source SHA in signed metadata. A later CHANGELOG-only
commit is therefore **not** equivalent for artifact promotion: finalize the
changelog before starting, or rerun the producer to rebuild, sign, and notarize
the new final source. Never relabel previously signed bytes. When the eventual
tag selects the unchanged pretag SHA, use the successful preflight and validation
run IDs in ordinary promotion after the matching GitHub release exists (draft
or public).

### Resume a failed macOS notarization

A new signed preflight from `main` for the same tag and source automatically
resumes the newest resumable checkpoint per variant. Discovery uses exact
`macos-resume-<tag>-<variant>-<sha>` index artifacts from failed or cancelled
`main` dispatches of this workflow. Successful preflights are promoted, not
resumed. Set `ignore_checkpoints=true` to build fresh instead of discovering
checkpoints. Smoke, pretag, non-main, and promotion runs skip discovery.

For sources supporting `package-mac-dist.sh --checkpoint-only`, **Re-run
failed jobs** also works (`gh run rerun <run-id> --failed --repo openclaw/releases`).
The `prepare_variants` matrix calls one reusable workflow per architecture.
Each invocation builds, signs, audits, and retains its app, symbols, and signed
DMG in `build_and_sign`, then advances immediately to its own separate
`notarize_and_package` runner. Notarization verifies that checkpoint, notarizes
and staples the retained bytes, and produces the preflight artifacts and
appcast; it does not wait for sibling builds. Final collection still waits for
every architecture and rejects incomplete or mismatched variant artifacts. A
failed notarization job can be rerun without compiling or importing the Developer ID key again.

Rerunning one consumer also reruns the collector. Final aggregate artifacts are
replaced after their completeness and provenance checks; build checkpoints remain
immutable.

The immutable build inputs use `macos-signed-<tag><variant-suffix>-<run-id>-<attempt>`
artifacts with the same recovery checkpoint format. Each variant records its
actual build attempt and exact source SHA, so a later workflow attempt consumes
the original successful build, even if the source branch has advanced. Recovery
output is retained separately; it never overwrites the build input. Both have
30-day retention. Sources without `--checkpoint-only` keep the single-job
packaging path and can resume retained checkpoints on a new preflight.

Signed preflights retain a `macos-notarization-<tag>-<run-id>-<attempt>` Actions
artifact for universal builds and `macos-notarization-<tag>-<variant>-<run-id>-<attempt>`
for `arm64` and `x86_64` when packaging produces a valid recovery checkpoint. Each
contains the signed app, symbols, available DMG, Apple submission records, and
the producer's Sparkle tools. Private signing keys are never included. Retention
is 30 days; keep these payloads in Actions rather than the evidence ledger.

Explicit `resume_notarization_*` inputs pin a specific run and attempt for the
selected variants, even with `ignore_checkpoints=true`. Checkpoints created
before resume indexes were added are reachable only through these explicit
inputs. Use the checkpoint's exact public source commit and failed run attempt:

```bash
gh workflow run openclaw-macos-publish.yml --repo openclaw/releases --ref main \
  -f tag=vYYYY.M.PATCH -f source_ref=<checkpoint-source-sha> \
  -f preflight_only=true -f smoke_test_only=false \
  -f resume_notarization_run_id=<failed-run-id> \
  -f resume_notarization_run_attempt=<failed-run-attempt> \
  -f public_release_branch=release/YYYY.M.PATCH
```

The default `resume_notarization_variant=universal` preserves existing recovery
commands. Set it to `arm64` or `x86_64` to resume that variant, or `all` to resume
all three checkpoints from the same run and attempt. Unselected variants use
automatic discovery, then build if none match. Each pinned variant requires its
exact checkpoint; a missing or expired checkpoint fails that job without
rebuilding. Use `all` when all three checkpoints exist to avoid rebuilding any variant.

Recovery uses the same release authorization and `mac-release` environment. It verifies the producer,
release/source binding, checkpoint hashes, the app's variant feed and signing
identity, then resumes Apple submissions without rebuilding the selected app.
Selected recovery variants bypass `build_and_sign` and feed the notarization
job directly. New checkpoints always include the signed DMG. Older source-bound
checkpoints may need the original packager to create and sign a missing DMG;
only that legacy recovery path imports the Developer ID key in the notarization
job. The original Sparkle tools generate the final appcast.

Use the successful recovery run as `preflight_run_id` for ordinary promotion,
together with the successful validation run for the same source. Recovery does
not replace validation or allow direct promotion from a failed run. Once selected,
a checkpoint must pass every recovery check; missing/expired payloads, unsupported
recovery interfaces, or changed source commits fail without rebuilding. Discovery
builds fresh when no valid index and live checkpoint match; API failures stop
preparation.

The scripts use only Node.js built-ins and the Python standard library; no
dependency installation or build step is needed. Run local checks with Node.js 24
and Python 3:

```bash
node --check scripts/openclaw-release-evidence.mjs
node --check scripts/openclaw-release-evidence-from-full-validation.mjs
node --check scripts/release-npm-beta-floor.mjs
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
node --test 'tests/*.test.mjs'
```

The native packager checks `xcrun metal --version` and installs the separate
`MetalToolchain` component when the selected Xcode does not have it. This is
required for the bundled MLX voice helper even on VMs without a usable GPU;
compilation remains mandatory and installation failures stop packaging.

## Release Approval

An explicit request to release OpenClaw authorizes the macOS release through
validation, signing, notarization, and promotion. Do not ask for a separate
macOS approval after the release has already been authorized.

- real macOS preflight and promotion jobs must use `mac-release`
- `mac-release` has no required reviewers or wait timer; the authorized
  operator dispatches the release workflows
- the environment permits deployments only from this repo's `main` branch
- successful validation and signed preflight artifacts for the exact tag and
  source remain required before promotion
- read-only maintainers can inspect runs; repository permissions control who
  can dispatch them

Keep signing and promotion secrets in `mac-release`, with its main-only branch
policy intact. Do not approve a job on someone else's behalf or use an alternate
signing path to bypass an enforced rule. Organization owners manage the
environment policy; changes to that policy require explicit owner direction.

### macOS publisher identity

The private, organization-owned **OpenClaw macOS Publisher** GitHub App is
installed only on `openclaw/openclaw`. Its repository permissions are Contents
(write), Pull requests (write), Actions (read), and required Metadata (read).
It has no organization permissions, workflow-write permission, or ruleset bypass.

The `mac-release` environment in this repository holds
`MACOS_PUBLISHER_CLIENT_ID` as a variable and
`MACOS_PUBLISHER_APP_PRIVATE_KEY` as a secret. Prepared npm-package downloads
mint an Actions-read token immediately before use. Final promotion mints a
Contents-write/Pull-requests-write token after artifact transfers and provenance
checks. Both tokens are limited to `openclaw/openclaw` and revoked at job end.
Same-repository artifacts continue to use `GITHUB_TOKEN`.
Smoke mode rejects `prepared_package_run_id` because it has no signing environment.

Stable feed updates always open or update a PR from
`automation/macos-appcast-<version>` to `main`. The workflow does not push to
`main` or use the protected `release/*` namespace. Feeds become public only
after that PR merges. An already-current main feed is reported explicitly.
Reruns reuse only an open PR authored by this App, targeting main, with appcast-only
branch history. Ordinary fast-forward pushes preserve concurrent work; collisions,
unrelated history, and failed PR writes stop with a visible error.
An orphan branch requires a maintainer to inspect its ownership and recover it
explicitly before retrying; the workflow never force-pushes or takes it over.

## Release Evidence

The evidence workflows write release summaries under `evidence/<release-id>/`.
Each evidence directory contains:

- `release-evidence.md`
- `release-evidence.json`
- `index.json`
- `runs/<label>.json`

Evidence records include release ref provenance, npm package metadata, run URLs,
workflow names, refs, SHAs, pass/fail state, timing summaries, artifact names,
artifact sizes, and selected release performance summaries.

Evidence records do not store raw logs, provider payloads, live-channel
transcripts, signing material, credentials, environment dumps, or downloaded
release artifacts.

The [source review ruleset](https://github.com/openclaw/releases/rules) requires
approval from `@openclaw/release-managers-openclaw` for changes on `main`.
It exempts only the four generated evidence path patterns listed above. Workflows
check out source without materializing the evidence tree. Each evidence writer
validates the selected release's committed entries before loading them and
accepts only directories and ordinary, non-executable files. The publisher
also validates the selected release in its candidate tree. Windows Store
receipts are written and uploaded from the runner temporary directory.

Repository writers can change data at the exempt paths. Verify release decisions
against the linked workflow runs. If malformed evidence prevents a full local
checkout, clone with `--sparse` and run
`git sparse-checkout set --no-cone '/*' '!/evidence/'` to load the source. Repair
the affected record through a pull request before loading its evidence.

Both evidence workflows publish through pull requests with the existing ephemeral
`GITHUB_TOKEN` and `contents:write`, `pull-requests:write`, and `statuses:write`
permissions. They do not
require a persistent push PAT. Both writers run from `main`, share a per-release
concurrency group, and use
`automation/release-evidence/<release-key>-<evidence-tree>-<base-commit>` branches.
The release key hashes the release ID. Each payload and base gets an immutable
candidate; returning to a previously published payload creates a fresh PR.
A retry reuses a pending branch only when its complete evidence directory matches;
another pending or closed-unmerged generation requires maintainer inspection
before publishing more evidence for that release.
Publication requires a normal squash merge of the exact PR head and verifies the
complete evidence directory at the actual merge commit and fresh `origin/main`.
Before requesting a merge, the publisher requires an active, non-bypassable
ruleset with the strict `Publication merge admission` status check bound to GitHub
Actions, plus the non-fast-forward rule. An administrator must activate and verify
these rules with empty bypass lists. Runtime checks reject exposed bypasses;
GitHub may redact those lists from the workflow token, so their absence is not
runtime proof of the administrator-owned condition. Missing or unreadable
effective rules retain the PR and stop publication.
The publisher validates the candidate's single parent,
release directory, and branch identity before posting that status on its exact
head. Strict server-side admission prevents a later main update from silently
entering the merge; the actual squash parent is also verified afterward.

`.github/workflows/publication-source.yml` posts the neutral admission status only
for a current open PR targeting this repository's main branch at the event head.
It checks out only its trusted workflow revision, never executes PR code, and
writes no status for obsolete events. Payload, branch, and provenance validation
remain with the publisher, which also posts admission after its checks. The
whole `automation/release-evidence/` prefix is reserved for its generated
candidates. This workflow and the required ruleset must be active before
automatic evidence publication can complete.

Blocked or unconfirmed merges leave the PR and branch available and fail visibly.
Unrelated concurrent commits can be rebased; changes within the same evidence
directory fail with a request to regenerate from current main. Even an unchanged
local record is checked against fresh remote state before reporting success.
GitHub requires approval for `pull_request` workflows triggered by the repository
token. The publisher puts `[skip ci]` in its generated evidence commit so that
optional PR workflows do not hold automatic publication for approval. It validates
the candidate and posts the required admission status itself. Source CI retains
its full pull request trigger and uses source-only checkouts. Auth repair
verification must use a new, clearly labeled verification record because
regenerating an existing release ID overwrites its stored evidence.

### Manual Evidence

Manual evidence input format:

```text
<label> <owner/repo> <run-id> <blocking|advisory>
```

Example:

```text
full-release-validation openclaw/openclaw 24972498713 advisory
normal-ci openclaw/openclaw 24972500000 blocking
release-checks openclaw/openclaw 24972511111 blocking
```

Recommended labels:

```text
full-release-validation
normal-ci
release-checks
plugin-prerelease
product-performance
macos-validate
macos-preflight
macos-publish
npm-dist-tags
```

Mark a run as `blocking` when a release should not proceed without it passing.
Mark a run as `advisory` when it informed the release decision but should not
fail the release by itself.

### Full Validation Ingest

`OpenClaw Release Evidence From Full Validation` takes a completed
`openclaw/openclaw` full-validation run id, reads that parent run's logs,
extracts child run ids, and writes the same evidence directory shape.

Manual ingest example:

```bash
gh workflow run openclaw-release-evidence-from-full-validation.yml \
  --repo openclaw/releases \
  --ref main \
  -f full_validation_run_id=24977011361 \
  -f release_id=2026.4.24 \
  -f release_ref=v2026.4.24 \
  -f package_spec=openclaw@2026.4.24
```

## Storage Policy

Store only release summaries, normalized run metadata, artifact metadata, timing
summaries, package specs, and short release-manager notes here.

Do not commit:

- raw logs
- provider prompts or responses
- Matrix, Telegram, Discord, or other live-channel transcripts
- signing material, certificates, notarization credentials, or Sparkle keys
- token-bearing npm, GitHub, Apple, channel, or provider config
- downloaded release artifacts, `.zip`, `.dmg`, `.tgz`, or dSYM payloads
- secret-bearing environment dumps

Raw logs and bulky proof artifacts belong in GitHub Actions retention, external
artifact storage, or the public GitHub release when they are intended for users.

For a frozen source that has already been published while macOS signing is still
running, preflight accepts `prepared_package_run_id` from the successful public
FRV npm artifact producer. It verifies the run, exact source/tag/version, bundle
provenance, and SHA-256 of every package before invoking the native
`release:check --tarball` path. The source build and generated checks remain in
place; validation uses the sealed package instead of repacking against moving
npm dist-tags. Pass the same successful preflight and Swift validation runs to
promotion as usual.
