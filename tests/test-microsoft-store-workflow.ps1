[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repository = Split-Path $PSScriptRoot -Parent
$workflow = Get-Content (Join-Path $repository '.github/workflows/windows-store-publish.yml') -Raw
$step = [regex]::Match($workflow, '(?ms)^      - name: Submit and commit the approved Store update\r?\n.*?^        run: \|\r?\n(?<script>(?:^ {10}[^\r\n]*\r?\n|^\r?\n)+)')
if (-not $step.Success) { throw 'Unable to locate the Store publisher workflow entry point.' }
$invoke = [scriptblock]::Create([regex]::Replace($step.Groups['script'].Value, '(?m)^ {10}', ''))
$fixture = Join-Path ([IO.Path]::GetTempPath()) "central-store-workflow-$([guid]::NewGuid().ToString('N'))"
$location = Get-Location
$names = @('STORE_PRODUCT', 'APPROVED_SOURCE', 'MSSTORE_APPLICATION_ID', 'MSSTORE_TENANT_ID', 'MSSTORE_CLIENT_ID', 'MSSTORE_ASSERTION_FILE', 'BOOTSTRAP_SUBMISSION_ID',
    'FIXTURE_RECEIPT_STATUS', 'RUNNER_TEMP', 'GITHUB_OUTPUT', 'GITHUB_STEP_SUMMARY')
$original = @{}
foreach ($name in $names) { $original[$name] = [Environment]::GetEnvironmentVariable($name) }
try {
    [void][IO.Directory]::CreateDirectory((Join-Path $fixture 'scripts'))
    $env:RUNNER_TEMP = Join-Path $fixture 'runner-temp'
    [void][IO.Directory]::CreateDirectory($env:RUNNER_TEMP)
    Copy-Item (Join-Path $repository 'scripts/MicrosoftStore.psm1') (Join-Path $fixture 'scripts/MicrosoftStore.psm1')
    # Run the real workflow argument wiring and product owner. Replace only the
    # external publisher so this proof cannot authenticate or create a draft.
    [IO.File]::WriteAllText((Join-Path $fixture 'scripts/Submit-MicrosoftStore.ps1'), @'
param([string]$Channel, [string]$FlightId, [string]$BundlePath, [string]$PackageIdentityName, [string]$Publisher,
      [string]$BootstrapSubmissionId, [string]$ApplicationId, [string]$TenantId, [string]$ClientId, [string]$ClientAssertionFile, [string]$EvidencePath)
[IO.File]::WriteAllText((Join-Path $PWD 'called.json'), (@{
    bootstrap = $BootstrapSubmissionId; channel = $Channel; flightId = $FlightId; bundle = [IO.Path]::GetFileName($BundlePath); identity = $PackageIdentityName
} | ConvertTo-Json))
[void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($EvidencePath, $PWD.Path)))
[IO.File]::WriteAllText([IO.Path]::GetFullPath($EvidencePath, $PWD.Path), (@{ status = $env:FIXTURE_RECEIPT_STATUS; pendingSubmissionId = 'human-draft' } | ConvertTo-Json))
'@)
    Set-Location $fixture
    $env:MSSTORE_APPLICATION_ID = 'fixture'
    $env:MSSTORE_TENANT_ID = '11111111-1111-1111-1111-111111111111'
    $env:MSSTORE_CLIENT_ID = '22222222-2222-2222-2222-222222222222'
    $env:MSSTORE_ASSERTION_FILE = 'fixture.jwt'
    $env:GITHUB_OUTPUT = Join-Path $fixture 'output'
    $env:GITHUB_STEP_SUMMARY = Join-Path $fixture 'summary'
    $env:FIXTURE_RECEIPT_STATUS = 'committed'
    foreach ($case in @(
        @{ product = 'gateway'; channel = 'production'; flightId = ''; bundleName = 'OpenClawGateway-2026.11.1-msix.0-store.msixbundle'; identity = 'OpenClawFoundation.OpenClawGateway' },
        @{ product = 'gateway'; channel = 'development'; flightId = '33333333-3333-3333-3333-333333333333'; bundleName = 'OpenClawGateway-2026.11.1-beta.2-msix.0-store.msixbundle'; identity = 'OpenClawFoundation.OpenClawGateway' },
        @{ product = 'companion'; channel = 'production'; flightId = ''; bundleName = 'OpenClaw.msixbundle'; identity = 'OpenClawFoundation.OpenClaw' },
        @{ product = 'companion'; channel = 'development'; flightId = 'abcdefab-3333-4444-9999-123456abcdef'; bundleName = 'OpenClaw.msixbundle'; identity = 'OpenClawFoundation.OpenClaw' }
    )) {
        $env:BOOTSTRAP_SUBMISSION_ID = if ($case.channel -ceq 'development') { '123' } else { '' }
        $env:STORE_PRODUCT = $case.product
        $env:APPROVED_SOURCE = $case | ConvertTo-Json -Compress
        & $invoke
        $called = Get-Content called.json -Raw | ConvertFrom-Json
        foreach ($property in @('channel', 'flightId', 'identity')) {
            if ($called.$property -cne $case.$property) { throw "Workflow changed the approved destination: $property" }
        }
        if ($called.bootstrap -cne $env:BOOTSTRAP_SUBMISSION_ID) { throw 'Bootstrap approval lost.' }
        if ($called.bundle -cne $case.bundleName) { throw 'Workflow changed the approved bundle.' }
        $retained = Get-Content (Join-Path $env:RUNNER_TEMP 'store-receipts/approved-source.json') -Raw | ConvertFrom-Json
        if (Test-Path (Join-Path $fixture 'evidence')) { throw 'Store receipt was written inside the checkout.' }
        if ($retained.flightId -cne $case.flightId -or $retained.channel -cne $case.channel) {
            throw 'Workflow lost the approved Store destination from its receipt.'
        }
        Remove-Item called.json
    }
    if (Test-Path $env:GITHUB_OUTPUT) { throw 'A committed submission reported Partner Center as busy.' }
    $env:FIXTURE_RECEIPT_STATUS = 'blocked'
    & $invoke
    if ((Get-Content $env:GITHUB_OUTPUT -Raw) -notmatch '(?m)^blocked=true$' -or
        (Get-Content $env:GITHUB_STEP_SUMMARY -Raw) -notmatch 'human-draft') {
        throw 'A blocked submission did not ask for approval again.'
    }
    Write-Host 'Store workflow destination handoff: 5 scenarios passed.'
} finally {
    Set-Location $location
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name, $original[$name]) }
    Remove-Item $fixture -Recurse -Force -ErrorAction SilentlyContinue
}

# Check the actual job conditions, not just the downstream submission arguments.
$recovery = Get-Content (Join-Path $repository '.github/workflows/windows-store-flight-recovery.yml') -Raw
if ($recovery -notmatch '(?s)approve-recovery:.*?environment: release-evidence.*?recover:\s+needs: approve-recovery' -or
    $workflow -notmatch "(?s)approve-production:.*?if: fromJSON\(needs.source.outputs.source_json\).channel == 'production'\s+runs-on: ubuntu-latest\s+environment: release-evidence" -or
    $workflow -notmatch 'needs: \[source, approve-production\]') { throw 'Missing protected Store dependency.' }
$condition = [regex]::Match($workflow, '(?s)\n  publish:.*?if: >-\s*(.*?)\s+runs-on:').Groups[1].Value
$expected = @"
!cancelled() && needs.source.result == 'success' &&
((fromJSON(needs.source.outputs.source_json).channel == 'production' && needs.approve-production.result == 'success') ||
(fromJSON(needs.source.outputs.source_json).channel == 'development' && needs.approve-production.result == 'skipped'))
"@
if (($condition -replace '\s+', ' ') -cne ($expected -replace '\s+', ' ')) { throw 'Unexpected Store publish gate.' }
if (-not $workflow.Contains("if: `${{ !cancelled() && needs.publish.result == 'success' && needs.publish.outputs.blocked == 'true' }}")) {
    throw 'Development retries must tolerate skipped approval, not failed or cancelled publication.'
}
