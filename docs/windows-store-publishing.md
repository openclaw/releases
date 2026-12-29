# Approve a Windows Microsoft Store publication

`openclaw/releases` owns Microsoft Store submission for Gateway and Companion.
The Windows repositories build and qualify unsigned MSIX bundles. Their request
workflows and the core Gateway handoff can queue this central workflow; they
cannot approve it or use the central Store identity.

## Request and approve

Select an already successful canonical source run. Gateway uses a main-branch
`gateway-msix.yml` Store-only or official build. Gateway production requires a
stable source; Development requires an official beta build with its packaging
GitHub prerelease already published. Companion production uses a final stable
tag's `ci.yml` run or an approved `promote-alpha-release.yml` run; its Development
flight uses a published alpha tag's successful `ci.yml` run. Cross-channel, PR,
failed, foreign, expired, and stale-attempt sources are rejected.

```powershell
gh workflow run windows-store-publish.yml --repo openclaw/releases --ref main `
  -f product=gateway -f run_id=SOURCE_RUN_ID -f channel=production
```

Use `product=companion` for the Companion Store product. A successful dispatch
means only that the request was accepted, not that Microsoft accepted a package.
Use `product=gateway -f channel=development` for a beta flight request. Both
Gateway destinations use the same `microsoft-store-gateway` credential environment
without a release-manager gate. Production submission requires the separate
`microsoft-store-approval` gate.

The source job checks the actual environment protection, published source,
artifact identity, package identity/version, and bundle bytes without Store
credentials. Review its summary before approving: source and release-identity
tags/commits, source pipeline/run/attempt, package version, artifact ID, publisher
code commit, and bundle SHA-256. Gateway's payload and independently selected
release identity remain separate facts. Approval also binds the Store destination
and configured flight GUID. Main-only source pipelines must belong to the actual
main branch history; an unqualified run branch name is not sufficient. This
ancestry check does not establish that a commit received PR review.
Build qualification owns MSIX composition,
architecture, reserved-version allocation, inventory, and installed-upgrade proof;
the publisher does not rebuild or introduce another version-allocation policy.

Only `@openclaw/release-managers-openclaw` can approve the product's environment.
The approved job downloads the same artifact ID and rechecks current source,
attempt, release, hash, and protection settings before requesting an OIDC assertion.
It executes only central scripts pinned to the workflow commit, never scripts
downloaded from a source repository or artifact. The existing publisher preserves
product metadata, owns only its created draft, and never deletes an ambiguously
accepted commit.

The main-branch source review rule requires release-manager approval for changes
to the publisher and other source. The Store environment separately requires
approval of the selected production product, source and package bytes before credential
use. The evidence workflows publish data-only pull requests through their
existing repository token.

The preapproval source facts and Microsoft commit receipt are retained for 90 days.
`CommitStarted` is commit acceptance, not certification or public availability.
Follow that submission in Partner Center. On a failed or ambiguous upload/commit,
inspect the retained run and draft before another request; do not rebuild or
republish npm to recover Store delivery. Requests for the same product serialize
and do not cancel an active upload, including concurrent production/flight requests.

If Partner Center already has a pending submission for the destination (a
draft, a submission in certification, or an unfinished rollout), the approved
run submits nothing and records `status=blocked` with the pending submission ID.
The publisher never replaces that submission. The run then requests the same
release again; a production run requires approval again, while Development
retries without release-manager approval once the pending submission is finished
or deleted in Partner Center. It skips that request when
a newer request for the product is already queued.

## Companion alpha Development flight

Use `product=companion -f channel=development` for a qualified published alpha.
Configure repository variables `MSSTORE_COMPANION_DEVELOPMENT_FLIGHT_ID` and
`MSSTORE_COMPANION_DEVELOPMENT_ENABLED` in `openclaw/releases`. Leave activation
unset or `false` until manual qualification. The flight GUID must belong to the
Companion product; it is never taken from the Gateway configuration or caller.
Development requests do not require release-manager approval. Production requests
require the separate `microsoft-store-approval` gate. Both retain the existing
`microsoft-store-companion` credential environment and OIDC subject.

The source must retain its unsigned `OpenClaw.msixbundle` and current-attempt
`store-release-source-<attempt>` witness. Central validation binds the published
alpha tag and commit, run, attempt, artifact and bundle hash. Stable promotions
cannot target Development and alphas cannot target production. Native automatic
requests additionally require `MSSTORE_DEVELOPMENT_ENABLED` in the Node repository;
the central activation flag is independently rechecked after approval.

Use the protected first-flight bootstrap below, then verify certification
and a tester's Store install/upgrade with retained data before enabling either
automatic-request flag. Successful fixtures or request acceptance are not that
proof. The builder retains ownership of MSIX versions and upgrade qualification.

## Gateway beta Development flight

Gateway betas are delivered through the existing **Development** package flight,
not the public production submission or a separate public `/beta` listing. Enroll
testers' Microsoft Store accounts in that flight's known-user group. Flight IDs
are product-specific; do not use the Companion flight or the numeric initial
submission ID. Verify the GUID with Microsoft's
[flight API](https://learn.microsoft.com/en-us/windows/uwp/monetize/get-a-flight).

Configure these **repository Actions variables in `openclaw/releases`**, not
environment overrides or caller inputs:

- `MSSTORE_GATEWAY_DEVELOPMENT_FLIGHT_ID`: the verified Gateway flight GUID. It
  is nonsecret so the credential-free source job can show it before approval.
- `MSSTORE_GATEWAY_DEVELOPMENT_ENABLED`: leave unset until qualification, then
  set to `true` to admit automated beta requests. Case variants of `true` work.

After setup, use an explicit manual request with `channel=development` and
`automatic=false` for qualification. It still validates the source but does not
require release-manager approval. Use the protected first-flight bootstrap below; ordinary publishing never adopts
or deletes a foreign draft. Verify commit
acceptance, certification, and an enrolled tester's real Store install/upgrade
with retained data before activating automation. Neither an existing flight nor
passing fixtures establish this live delivery proof.

The coordinated core handoff sends `automatic=true`, builds the exact published
beta version/commit with packaging `release_channel=beta`, `signing_mode=official`,
and `publish_release=true`, then requests the central Development destination.
It retains signed GitHub assets and a separate unsigned Store bundle; sideload
packages are never uploaded to the Store. Use a protected release-tooling cut
containing that handoff; merging main does not update older frozen tooling refs.

Gateway source runs must retain `openclaw-gateway-msix-store-submission-<attempt>`,
`store-release-source-<attempt>`, and the immutable source-resolution artifact.
The witness binds run/attempt, pipeline commit, release channel/tag, bundle name,
and SHA-256. Missing historical witnesses are rejected, not reconstructed. Beta
also requires the published packaging prerelease to match that pipeline commit.
Production and Development cannot consume each other's release channel. Store
version allocation remains the builder's shared revision-zero stable/beta
sequence, with its existing installed-upgrade proof; the central publisher does
not allocate another version or rebuild the bundle.

The flight GUID, activation flag, source authority, and approved bytes are checked
again after approval. Pausing automation or changing the flight while a request
waits prevents that old approval from publishing. The publisher uses
[`flightPackages` and flight-scoped submissions](https://learn.microsoft.com/en-us/windows/uwp/monetize/manage-flight-submissions),
preserves flight settings and foreign production drafts, and retains channel,
flight GUID, and Microsoft commit acceptance in its receipt. No extra Store
identity, PAT, per-flight environment, or federation is required.

## Administrator cutover

These are required settings, not changes applied by merging the YAML. Until the
two environments have the exact required team/main/no-bypass protection, the
publisher fails before credential use. Repository and cloud administrators must
complete and read back the following cutover before enabling requests. The
source-review ruleset is managed separately from this Store cutover.

1. Verify `@openclaw/release-managers-openclaw` is team ID `16590423` and has
   access to review deployments in `openclaw/releases`.
2. Create/update the environments from `config/windows-store-environments.json`.
   For each, create the single deployment branch policy `{ "name": "main",
   "type": "branch" }` and remove other patterns. The templates allow an initiating
   release manager to approve, matching Node's existing stable-promotion policy;
   only `microsoft-store-approval` requires the named team; credential environments
   have no reviewers or wait timers. Set prevent-self-review if a separate
   deployment initiator/approver is desired. App-dispatched jobs do not by themselves
   prove two distinct upstream humans.
3. Set `MSSTORE_TENANT_ID`, `MSSTORE_CLIENT_ID`, and `MSSTORE_APPLICATION_ID` as
   variables in each corresponding environment. Preserve the existing separate
   Gateway and Companion Entra applications and Partner Center product roles.
   Keep GitHub App `2729701` / `GH_APP_PRIVATE_KEY` available to these central
   workflows, with the necessary installations. Reader tokens use only Actions
   read and Contents read on core and both Windows repositories. Requesters use
   only Actions write on `releases`. No additional evidence-writer App grants are
   needed for this rollout. Verify grants rather than assuming them.
4. Reconcile/drain existing native Store runs and drafts. In the actual Store
   tenant, replace each native writer federation with its corresponding central
   environment federation. Audit other federated writers, passwords/certificates,
   and separate manual publishing access. Avoid a parallel unapproved writer
   window; removing a federation does not recall already-issued access tokens.
5. Read this repository's current OIDC subject configuration. With the currently
   configured prefix `repo:openclaw/releases`, use issuer
   `https://token.actions.githubusercontent.com`, audience
   `api://AzureADTokenExchange`, and subjects:
   - Gateway: `repo:openclaw/releases:environment:microsoft-store-gateway`
   - Companion: `repo:openclaw/releases:environment:microsoft-store-companion`
   Recompute if immutable/custom subjects are enabled. Remove native repository
   trusts; deleting their YAML or variables alone does not remove cloud authority.
6. For Gateway, land [beta support #246](https://github.com/openclaw/openclaw-windows-packaging/pull/246)
   and [Store flight artifacts #247](https://github.com/openclaw/openclaw-windows-packaging/pull/247)
   before the [request-only cutover #212](https://github.com/openclaw/openclaw-windows-packaging/pull/212),
   [Companion request-only cutover](https://github.com/openclaw/openclaw-windows-node/pull/1891),
   and [core handoff](https://github.com/openclaw/openclaw/pull/181446) together with
   the central owner. Preserve Node's separate stable-promotion gate. Gateway packaging's
   compatibility request is manual-only; core owns its normal automatic request,
   avoiding duplicate native/core dispatches. Companion's `MSSTORE_ENABLED` switch
   may queue requests after a successful eligible stable release; it never bypasses
   central approval. No new PAT or persistent Microsoft Store secret is required.
   Copy the native Gateway flight GUID into the central repository variable above,
   and retire native `MSSTORE_ENABLED` / `MSSTORE_DEVELOPMENT_ENABLED` flags.
   Keep Development automation disabled until its qualified manual rehearsal.

Use `gh api repos/openclaw/releases/environments/ENV` and its
`deployment-branch-policies` endpoint to verify the exact team and main-only/no-bypass
environment settings. These deployment checks are independent of the source
review ruleset and the evidence publication controls.

After setup, first prove an ordinary writer can queue but not approve a request,
and that old/native identities, wrong refs, revoked source authority, and substituted
bundles are rejected. A live Store submission requires explicit release authority;
local fixtures and a configured identity do not establish live acceptance.

## Validate publisher changes locally

From the repository root in PowerShell 7:

```powershell
./tests/test-microsoft-store-authorization.ps1
./tests/test-microsoft-store-submission.ps1
./tests/test-microsoft-store-flight.ps1
./tests/test-microsoft-store-workflow.ps1
git diff --check
```

These use synthetic GitHub/Store responses and workflow handoff fixtures. They
cannot authenticate, submit a real bundle, prove environment enforcement, or
establish certification/tester delivery. Run the repository's Python and Node
workflow suites for CI/workflow changes as described in the README.

## Recover a never-published Development flight

Use `windows-store-flight-recovery.yml` on reviewed `main`, under the same
product-specific release-manager environment, OIDC identity, and concurrency key
as publication. It cannot upload packages, commit submissions, change tester
membership, or write production submissions. Its run title identifies the exact
operation, configured flight, draft, and existing tester group before approval.

Start with `operation=inspect`. Creation returns an initial pending submission;
keep it. The endpoint reference incorrectly says creation has no submissions,
but Microsoft's [Python sample](https://learn.microsoft.com/en-us/windows/uwp/monetize/python-code-examples-for-the-windows-store-submission-api#create-a-package-flight)
and [StoreBroker New-ApplicationFlight](https://github.com/microsoft/StoreBroker/blob/master/StoreBroker/StoreIngestionFlightingApi.ps1)
explicitly use the automatically created first submission. Live API behavior
matches those implementations. Deleting that initial submission can delete the
entire never-published flight. Do not use a create/delete loop.

- `create`: require the configured old GUID to be absent and no Development flight
  in a complete inventory; create Development for the exact existing tester group.
- `migrate-empty-flight`: preserve the exact empty, never-published legacy
  Development flight and create **Development (API)** for the same sole tester
  group. Approval names the old GUID and exact empty `PendingCommit` draft.
  A complete inventory must show no existing Development (API) flight; a repeated
  or ambiguous create fails closed. The receipt records `preservedFlightId`, the
  new GUID, and its initial submission. No existing flight, draft, tester group,
  or production submission is updated or deleted.

Portal-owned flights can reject API deletion of the whole flight as well as the
initial draft. Migration therefore does not try deletion or require Partner
Center cleanup. The old empty flight stays inert. Configure only the new API-owned
GUID for publishing; its first pending submission is used exactly once, and
subsequent releases use the ordinary automated publisher. Creating the destination
without `rankHigherThan` gives it highest rank per Microsoft's flight API contract.

Both operations retain the new flight GUID and `initialSubmissionId`, verify the
same name/group, no published submission, and that exact empty pending draft.
Only `status=verified` proves completed readback. An intent-only receipt means
inspect and reconcile, never blindly retry a mutation. There is no flight or initial-draft delete operation.

After verification, update and read back the central product's
`MSSTORE_*_DEVELOPMENT_FLIGHT_ID`. Request a fresh manual publication bound to the
new flight and original qualified source run:

```sh
gh workflow run windows-store-publish.yml --repo openclaw/releases --ref main \
  -f product=companion -f channel=development -f automatic=false \
  -f run_id=SOURCE_RUN_ID -f bootstrap_submission_id=VERIFIED_INITIAL_SUBMISSION_ID
```

The initial ID appears in the run title and approval summary. It is accepted only
for manual Development requests. On that explicit manual request, the publisher
requires that exact pending ID, no published flight submission, and an empty
`PendingCommit` draft for the configured flight. It updates that draft directly;
it does not POST another submission or delete the initial draft on failure.
A partially uploaded or ambiguously committed bootstrap requires inspection, not
a blind retry. Normal automated requests omit this input and still never replace a
preexisting pending submission. Production behavior is unchanged.

Portal-created drafts cannot be updated, deleted or committed with the ingestion
API. Migrating an explicitly approved empty flight creates a separate API-owned
initial draft without changing the legacy flight. Do not edit that draft in Partner Center: Microsoft's API prerequisite
warns that portal edits revoke API write eligibility.

Recovery is not publication. Verify the exact Microsoft commit receipt, then
certification and an enrolled tester's installation/upgrade separately.

API contracts:
[create a flight without a submission](https://learn.microsoft.com/en-us/windows/uwp/monetize/create-a-flight),
[delete only a flight submission](https://learn.microsoft.com/en-us/windows/uwp/monetize/delete-a-flight-submission),
[list flights](https://learn.microsoft.com/en-us/windows/uwp/monetize/get-flights-for-an-app).


## Stable-only approval rollout

Windows Companion CI calls this repository directly through
`submit-microsoft-store.yml` -> `windows-store-publish.yml`; core's
`windows-node-release.yml` is not part of that handoff.

Release approval is separate from credential access. Alpha/beta signing in the
Node repository and Development Store flights run without release-manager gates.
Stable signing requires `stable-signing-approval` in the Node repository;
production Store submission requires `microsoft-store-approval` here. Existing
stable final-publication and explicit manual flight-recovery approvals remain.
Windows retains its prevent-self-review policy and all three approval stages
for stable signing, asset preparation, and publication. The new approval-only
environments contain no secrets, variables, or OIDC trust.
The existing signing/Store environments and Entra subjects do not change.

A repository administrator performs this one-time GitHub-only rollout. The
command previews without `-Apply`; it does not modify Azure or publish releases.

1. Before merging the workflow changes, create the protected approval-only gates:

   ```powershell
   ./scripts/Set-WindowsReleaseApprovalPolicy.ps1 -Repository openclaw/releases -Phase prepare -Apply
   ./scripts/Set-WindowsReleaseApprovalPolicy.ps1 -Repository openclaw/openclaw-windows-node -Phase prepare -Apply
   ```

2. Merge the matching workflow changes in both repositories. Keep the old
   credential-environment reviewers until these changes are on `main`.
3. Pause release dispatch, finish/cancel active release and Store workflows, and
   run the cutover. It verifies the merged routing and stable reviewers before
   removing reviewers/wait timers from the existing credential environments.
   Branch policies, environment variables, secrets, and OIDC subjects are preserved.

   ```powershell
   ./scripts/Set-WindowsReleaseApprovalPolicy.ps1 -Repository openclaw/releases -Phase cutover -Apply
   ./scripts/Set-WindowsReleaseApprovalPolicy.ps1 -Repository openclaw/openclaw-windows-node -Phase cutover -Apply
   ```

4. Read the verified result, resume dispatch, and check a new Development run
   skips the stable approval job while a stable run waits there. Existing queued
   runs are not upgraded by merging workflow changes; use new runs after cutover.

If a command fails, inspect the named GitHub environment/run before retrying.
A partial cutover can leave extra approval waits, not a reason to remove stable
protection manually. This rollout changes GitHub approval placement only, not
Store certification, production eligibility, artifact/signature checks, or Azure trust.
