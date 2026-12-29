$ErrorActionPreference = 'Stop'
$global:PolicyTest_calls = [Collections.Generic.List[object]]::new()
$global:PolicyTest_active = $false
$global:PolicyTest_merged = $true
$global:PolicyTest_reviewers = @([pscustomobject]@{ type = 'Team'; reviewer = [pscustomobject]@{ id = 16590423 } })
$global:PolicyTest_credentialWrites = @{}
function global:gh {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
    $global:LASTEXITCODE = 0
    $path = $Arguments[1]
    $method = $Arguments[[array]::IndexOf($Arguments, '--method') + 1]
    $body = $null
    if ($Arguments -contains '--input') { $body = Get-Content $Arguments[[array]::IndexOf($Arguments, '--input') + 1] -Raw | ConvertFrom-Json }
    $global:PolicyTest_calls.Add(@{ path = $path; method = $method; body = $body })
    $response = if ($path -like '*deployment-branch-policies') {
        @{ branch_policies = @(@{ name = 'main'; type = 'branch' }) }
    } elseif ($path -like '*actions/workflows/*/runs?*') {
        @{ total_count = [int]$global:PolicyTest_active }
    } elseif ($path -like '*contents/*') {
        $source = if (-not $global:PolicyTest_merged) { 'old workflow' }
            elseif ($path -like '*flight-recovery*') { 'needs: approve-recovery' }
            elseif ($path -like '*ci.yml*') { "environment: stable-signing-approval`nneeds: [change-classification, metadata, approve-stable-signing]" }
            else { "environment: microsoft-store-approval`nneeds: [source, approve-production]" }
        @{ content = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($source)) }
    } elseif ($path -like '*environments/*') {
        $gate = $path -like '*-approval'
        if (-not $gate -and $method -ceq 'PUT') { $global:PolicyTest_credentialWrites[$path] = $body }
        $rules = if ($gate) { @(@{ type = 'required_reviewers'; reviewers = $global:PolicyTest_reviewers; prevent_self_review = $path -like '*stable-signing-approval' }) }
            elseif ($global:PolicyTest_credentialWrites.ContainsKey($path)) { @() }
            else { @(@{ type = 'required_reviewers'; reviewers = $global:PolicyTest_reviewers; prevent_self_review = $path -like '*stable-signing-approval' }) }
        @{ can_admins_bypass = $false; protection_rules = @($rules); deployment_branch_policy = @{ custom_branch_policies = $true; protected_branches = $false } }
    } else { throw "Unexpected policy API call: $path" }
    $response | ConvertTo-Json -Depth 20
}
try {
    foreach ($repository in @('openclaw/releases', 'openclaw/openclaw-windows-node')) {
        foreach ($scenario in @('preview', 'prepare', 'active', 'unmerged', 'missing-reviewer', 'success')) {
            $global:PolicyTest_calls.Clear()
            $global:PolicyTest_credentialWrites = @{}
            $global:PolicyTest_active = $scenario -ceq 'active'
            $global:PolicyTest_merged = $scenario -cne 'unmerged'
            $originalReviewers = $global:PolicyTest_reviewers
            if ($scenario -ceq 'missing-reviewer') { $global:PolicyTest_reviewers = @() }
            $rejected = $false
            try {
                & (Join-Path $PSScriptRoot '../scripts/Set-WindowsReleaseApprovalPolicy.ps1') -Repository $repository -Phase $(if ($scenario -ceq 'prepare') { 'prepare' } else { 'cutover' }) -Apply:($scenario -cne 'preview')
            } catch { $rejected = $true }
            $global:PolicyTest_reviewers = $originalReviewers
            $shouldReject = $scenario -cin @('active', 'unmerged', 'missing-reviewer')
            if ($rejected -ne $shouldReject) { throw "Unexpected policy outcome: $repository/$scenario" }
            $writes = $global:PolicyTest_credentialWrites
            $expected = if ($scenario -ceq 'success') { if ($repository -ceq 'openclaw/releases') { 2 } else { 1 } } else { 0 }
            if ($writes.Count -ne $expected) { throw "Unexpected credential writes: $repository/$scenario" }
            foreach ($write in $writes.Values) {
                if (@($write.reviewers).Count -ne 0 -or $write.wait_timer -ne 0 -or $write.can_admins_bypass -ne $false -or $write.deployment_branch_policy.custom_branch_policies -ne $true) {
                    throw 'Cutover changed unrelated environment policy or retained approval.'
                }
            }
            foreach ($call in @($global:PolicyTest_calls | Where-Object { $_.method -ceq 'PUT' -and $_.path -like '*-approval' })) {
                if ($call.body.prevent_self_review -ne ($repository -ceq 'openclaw/openclaw-windows-node')) { throw 'Stable self-review policy changed.' }
            }
            if ($scenario -ceq 'preview' -and $global:PolicyTest_calls.Count -ne 0) { throw 'Preview touched GitHub.' }
        }
    }
    Write-Host 'Approval-policy cutover: 12 synthetic GitHub scenarios passed.'
} finally {
    Remove-Item Function:/global:gh
    Remove-Variable PolicyTest_* -Scope Global
}
