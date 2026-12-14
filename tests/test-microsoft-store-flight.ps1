[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = Join-Path ([IO.Path]::GetTempPath()) "store-flight-$([guid]::NewGuid().ToString('N'))"
$flightId = 'abcdefab-3333-4444-9999-123456abcdef'
$applicationPath = 'https://manage.devcenter.microsoft.com/v1.0/my/applications/TESTPRODUCT'
$flightPath = "$applicationPath/flights/$flightId"
function Copy-Fixture($Value) { $Value | ConvertTo-Json -Depth 100 | ConvertFrom-Json }
function Reset-Fixture {
    $global:StoreFlightTest_calls = [Collections.Generic.List[string]]::new()
    $global:StoreFlightTest_pending = $null
    $global:StoreFlightTest_scenario = ''
    $global:StoreFlightTest_published = [pscustomobject]@{
        Id = 'published'; FlightId = $flightId; FlightPackages = @()
        TargetPublishMode = 'Immediate'; NotesForCertification = 'Fixture instructions'
        PackageDeliveryOptions = [pscustomobject]@{
            PackageRollout = [pscustomobject]@{ IsPackageRollout = $false; PackageRolloutPercentage = 0 }
        }
        FileUploadUrl = 'https://example.invalid/upload'
    }
}
$http = {
    param($Method, $Uri, $Headers, $Body, $ContentType)
    $applicationPath = 'https://manage.devcenter.microsoft.com/v1.0/my/applications/TESTPRODUCT'
    $flightPath = "$applicationPath/flights/abcdefab-3333-4444-9999-123456abcdef"
    $global:StoreFlightTest_calls.Add("$Method $Uri")
    if ($Uri -like 'https://login.microsoftonline.com/*') {
        return [pscustomobject]@{ access_token = 'fixture'; expires_in = 3600 }
    }
    if ($Method -eq 'Get' -and $Uri -ceq $applicationPath) {
        return [pscustomobject]@{
            Id = 'TESTPRODUCT'; PackageIdentityName = 'Test.Product'; PublisherName = 'CN=Test'
            # A production draft must neither block nor become a flight target.
            PendingApplicationSubmission = [pscustomobject]@{ Id = 'unrelated-production-draft' }
        }
    }
    if ($Method -eq 'Get' -and $Uri -ceq $flightPath) {
        return [pscustomobject]@{
            FlightId = switch ($global:StoreFlightTest_scenario) {
                'wrong-flight' { '11111111-1111-1111-1111-111111111111' }
                'malformed-flight' { 'wrong' }
                'uppercase-response' { $flightId.ToUpperInvariant() }
                default { $flightId }
            }
            GroupIds = if ($global:StoreFlightTest_scenario -eq 'no-group') { @() } else { @('testers') }
            PendingFlightSubmission = if ($global:StoreFlightTest_pending) { [pscustomobject]@{ Id = $global:StoreFlightTest_pending } } else { $null }
            LastPublishedFlightSubmission = if ($global:StoreFlightTest_scenario -like 'first-flight*') { $null } else { [pscustomobject]@{ Id = 'published' } }
        }
    }
    if ($Method -eq 'Get' -and $Uri -ceq "$flightPath/submissions/published") { return Copy-Fixture $global:StoreFlightTest_published }
    if ($Method -eq 'Post' -and $Uri -ceq "$flightPath/submissions") {
        $global:StoreFlightTest_draft = Copy-Fixture $global:StoreFlightTest_published
        $global:StoreFlightTest_draft.Id = 'owned'
        $global:StoreFlightTest_pending = 'owned'
        return Copy-Fixture $global:StoreFlightTest_draft
    }
    if ($Method -eq 'Get' -and $Uri -ceq "$flightPath/submissions/$global:StoreFlightTest_pending") { return Copy-Fixture $global:StoreFlightTest_draft }
    if ($Method -eq 'Put' -and $Uri -ceq "$flightPath/submissions/$global:StoreFlightTest_pending") {
        $global:StoreFlightTest_draft = $Body | ConvertFrom-Json
        if ($global:StoreFlightTest_draft.PSObject.Properties.Name -contains 'ApplicationPackages' -or
            @($global:StoreFlightTest_draft.FlightPackages).Count -ne 1 -or
            $global:StoreFlightTest_draft.FlightPackages[0].FileName -cne 'fixture.msixbundle') {
            throw 'Flight upload used the wrong package contract.'
        }
        return Copy-Fixture $global:StoreFlightTest_draft
    }
    if ($Method -eq 'Post' -and $Uri -ceq "$flightPath/submissions/$global:StoreFlightTest_pending/Commit") {
        if ($global:StoreFlightTest_scenario -like '*lost-commit') { throw 'Lost commit response.' }
        $global:StoreFlightTest_pending = $null
        return [pscustomobject]@{ Status = 'CommitStarted' }
    }
    if ($Method -eq 'Delete' -and $Uri -in @("$flightPath/submissions/owned", "$flightPath/submissions/123")) { $global:StoreFlightTest_pending = $null; return }
    throw "Unexpected request: $Method $Uri"
}
$upload = {
    param($Uri, $Path, $TimeoutSeconds)
    if ($Uri -cne 'https://example.invalid/upload' -or -not (Test-Path $Path)) { throw 'Invalid upload.' }
    switch ($global:StoreFlightTest_scenario) {
        'first-flight-upload-fail' { throw 'Upload failed.' }
        'metadata-drift' { $global:StoreFlightTest_draft.NotesForCertification = 'changed' }
        'wrong-submission-flight' { $global:StoreFlightTest_draft.FlightId = 'wrong' }
        'replaced-draft' { $global:StoreFlightTest_pending = 'foreign' }
        'package-drift' { $global:StoreFlightTest_draft.FlightPackages[0].FileName = 'changed.msixbundle' }
    }
}
function Invoke-Fixture([string]$Channel = 'development', [string]$Id = $flightId, [string]$Bootstrap = '') {
    $parameters = @{
        BundlePath = Join-Path $root 'fixture.msixbundle'
        ApplicationId = 'TESTPRODUCT'; PackageIdentityName = 'Test.Product'; Publisher = 'CN=Test'
        Channel = $Channel; FlightId = $Id; BootstrapSubmissionId = $Bootstrap
        TenantId = '11111111-1111-1111-1111-111111111111'
        ClientId = '22222222-2222-2222-2222-222222222222'
        ClientAssertionFile = Join-Path $root 'assertion'
        EvidencePath = Join-Path $root 'evidence.json'
        HttpInvoker = $http; UploadInvoker = $upload
    }
    & (Join-Path $PSScriptRoot '../scripts/Submit-MicrosoftStore.ps1') @parameters
}
function Assert-Rejected([scriptblock]$Action, [string]$Pattern) {
    try { & $Action } catch { if ($_.Exception.Message -notmatch $Pattern) { throw }; return }
    throw "Expected rejection: $Pattern"
}
try {
    New-Item (Join-Path $root 'bundle/AppxMetadata') -ItemType Directory -Force | Out-Null
    [IO.File]::WriteAllText((Join-Path $root 'bundle/AppxMetadata/AppxBundleManifest.xml'),
        '<Bundle><Identity Name="Test.Product" Publisher="CN=Test" /></Bundle>')
    [IO.Compression.ZipFile]::CreateFromDirectory((Join-Path $root 'bundle'), (Join-Path $root 'fixture.msixbundle'))
    [IO.File]::WriteAllText((Join-Path $root 'assertion'), 'fixture-assertion')
    foreach ($case in @('', 'first-flight', 'Development', 'DEVELOPMENT')) {
        Reset-Fixture
        $global:StoreFlightTest_scenario = $case
        Invoke-Fixture -Channel $(if ($case -in @('Development', 'DEVELOPMENT')) { $case } else { 'development' })
        $evidence = Get-Content (Join-Path $root 'evidence.json') -Raw | ConvertFrom-Json
        if ($evidence.channel -cne 'development' -or $evidence.flightId -cne $flightId -or
            $evidence.commitStatus -cne 'CommitStarted' -or $global:StoreFlightTest_pending) { throw 'Missing flight commit receipt.' }
        if ($global:StoreFlightTest_calls -match '/applications/TESTPRODUCT/submissions') { throw 'Flight touched production submissions.' }
    }
    foreach ($id in @($flightId.ToUpperInvariant(), "{$flightId}", $flightId.Replace('-', ''))) {
        Reset-Fixture
        Invoke-Fixture -Id $id
        $evidence = Get-Content (Join-Path $root 'evidence.json') -Raw | ConvertFrom-Json
        if ($evidence.flightId -cne $flightId -or $evidence.commitStatus -cne 'CommitStarted') {
            throw 'Equivalent configured flight ID did not produce a canonical receipt.'
        }
    }
    Reset-Fixture
    $global:StoreFlightTest_scenario = 'uppercase-response'
    $global:StoreFlightTest_published.FlightId = $flightId.ToUpperInvariant()
    Invoke-Fixture
    foreach ($case in @(
        @{ Name = 'wrong-flight'; Error = 'different flight' },
        @{ Name = 'malformed-flight'; Error = 'different flight' },
        @{ Name = 'no-group'; Error = 'tester group' },
        @{ Name = 'metadata-drift'; Error = 'preserve published product metadata' },
        @{ Name = 'wrong-submission-flight'; Error = 'different flight' },
        @{ Name = 'package-drift'; Error = 'mutation state changed' },
        @{ Name = 'replaced-draft'; Error = 'no longer the automation-owned' },
        @{ Name = 'lost-commit'; Error = 'Lost commit response' }
    )) {
        Reset-Fixture
        $global:StoreFlightTest_scenario = $case.Name
        Assert-Rejected { Invoke-Fixture } $case.Error
        if ($case.Name -eq 'lost-commit' -and ($global:StoreFlightTest_pending -cne 'owned' -or $global:StoreFlightTest_calls -match '^Delete ')) {
            throw 'Ambiguous flight commit was deleted.'
        }
        if ($case.Name -ne 'lost-commit' -and $global:StoreFlightTest_calls -match '/Commit$') { throw 'Invalid flight reached commit.' }
    }
    Reset-Fixture
    $global:StoreFlightTest_pending = 'foreign'
    Remove-Item (Join-Path $root 'evidence.json') -ErrorAction SilentlyContinue
    Invoke-Fixture 3>$null
    if ($global:StoreFlightTest_pending -cne 'foreign' -or $global:StoreFlightTest_calls -match '^Post .*flights|^Delete ') { throw 'Foreign draft changed.' }
    $blocked = Get-Content (Join-Path $root 'evidence.json') -Raw | ConvertFrom-Json
    if ($blocked.status -cne 'blocked' -or $blocked.pendingSubmissionId -cne 'foreign' -or $blocked.flightId -cne $flightId) {
        throw 'A pending flight submission did not produce a blocked receipt.'
    }
    Reset-Fixture
    Assert-Rejected { Invoke-Fixture -Id '' } 'requires the configured flight'
    Assert-Rejected { Invoke-Fixture -Channel production } 'must not specify a flight'
    if ($global:StoreFlightTest_calls.Count) { throw 'Invalid destination reached authentication.' }
    foreach ($channel in @('Development', 'DEVELOPMENT')) {
        Assert-Rejected { Invoke-Fixture -Channel $channel -Id '' } 'requires the configured flight'
    }
    foreach ($channel in @('Production', 'PRODUCTION')) {
        Assert-Rejected { Invoke-Fixture -Channel $channel } 'must not specify a flight'
    }
    if ($global:StoreFlightTest_calls.Count) { throw 'Case-variant destination reached authentication.' }
    foreach ($case in @('ok', 'wrong-id', 'published', 'nonempty', 'committed', 'wrong-submission-flight', 'upload-fail', 'lost-commit')) {
        Reset-Fixture
        $global:StoreFlightTest_scenario = 'first-flight'
        $global:StoreFlightTest_pending = '123'
        $global:StoreFlightTest_draft = Copy-Fixture $global:StoreFlightTest_published
        $global:StoreFlightTest_draft.Id = '123'
        $global:StoreFlightTest_draft | Add-Member Status 'PendingCommit'
        $expected = ''
        switch ($case) {
            'wrong-id' { $global:StoreFlightTest_pending = '456'; $expected = 'exact pending' }
            'published' { $global:StoreFlightTest_scenario = ''; $expected = 'never-published' }
            'nonempty' { $global:StoreFlightTest_draft.FlightPackages = @(@{ FileName = 'foreign' }); $expected = 'empty uncommitted' }
            'committed' { $global:StoreFlightTest_draft.Status = 'CommitStarted'; $expected = 'empty uncommitted' }
            'wrong-submission-flight' { $global:StoreFlightTest_draft.FlightId = 'wrong'; $expected = 'empty uncommitted' }
            'upload-fail' { $global:StoreFlightTest_scenario = 'first-flight-upload-fail'; $expected = 'Upload failed' }
            'lost-commit' { $global:StoreFlightTest_scenario = 'first-flight-lost-commit'; $expected = 'Lost commit' }
        }
        if ($expected) { Assert-Rejected { Invoke-Fixture -Bootstrap '123' } $expected }
        else {
            Invoke-Fixture -Bootstrap '123'
            $evidence = Get-Content (Join-Path $root 'evidence.json') -Raw | ConvertFrom-Json
            if ($evidence.bootstrapSubmissionId -cne '123' -or $evidence.commitStatus -cne 'CommitStarted') { throw 'Missing bootstrap evidence.' }
        }
        if ($global:StoreFlightTest_calls -match '^Delete ' -or $global:StoreFlightTest_calls -match '^Post .*/submissions$') {
            throw 'Initial flight draft was deleted or replaced.'
        }
        if ($expected -and $case -notin @('upload-fail', 'lost-commit') -and $global:StoreFlightTest_calls -match '^(Put|Post) https://manage') {
            throw 'Invalid initial draft was mutated.'
        }
    }
    Reset-Fixture
    Assert-Rejected { Invoke-Fixture -Channel production -Id '' -Bootstrap '123' } 'Bootstrap requires'
    Assert-Rejected { Invoke-Fixture -Bootstrap 'bad' } 'Bootstrap requires'
    if ($global:StoreFlightTest_calls.Count) { throw 'Invalid bootstrap reached authentication.' }
    Write-Host 'Store flight submission: 33 scenarios passed.'
} finally {
    Get-Variable -Scope Global -Name StoreFlightTest_* | Remove-Variable -Scope Global
    Remove-Item $root -Recurse -Force -ErrorAction SilentlyContinue
}
