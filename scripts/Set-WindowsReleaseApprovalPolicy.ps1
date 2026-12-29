[CmdletBinding()]
param(
    [ValidateSet('openclaw/releases', 'openclaw/openclaw-windows-node')]
    [string]$Repository = 'openclaw/releases',
    [ValidateSet('prepare', 'cutover')][string]$Phase = 'prepare',
    [switch]$Apply
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$windows = $Repository -ceq 'openclaw/openclaw-windows-node'
$gate = if ($windows) { 'stable-signing-approval' } else { 'microsoft-store-approval' }
$credentials = if ($windows) { @('release-signing') } else { @('microsoft-store-gateway', 'microsoft-store-companion') }
if (-not $Apply) {
    Write-Host "Preview only: $Phase on $Repository. Stable approval: $gate. Existing credential identities: $($credentials -join ', '). Use -Apply to change GitHub protection policy."
    return
}
function Invoke-PolicyApi([string]$Path, [string]$Method = 'GET', $Body) {
    $arguments = @('api', "repos/$Repository/$Path", '--method', $Method)
    $file = $null
    try {
        if ($null -ne $Body) {
            $file = [IO.Path]::GetTempFileName()
            [IO.File]::WriteAllText($file, ($Body | ConvertTo-Json -Depth 20))
            $arguments += @('--input', $file)
        }
        $result = & gh @arguments
        if ($LASTEXITCODE -ne 0) { throw "GitHub policy operation failed: $Method $Path. Inspect the remote outcome before retrying." }
        $result | ConvertFrom-Json -Depth 30
    } finally { if ($file) { Remove-Item -LiteralPath $file -Force } }
}
$policy = (Get-Content (Join-Path $PSScriptRoot '../config/windows-store-environments.json') -Raw | ConvertFrom-Json).'microsoft-store-approval'
$policy.prevent_self_review = $windows
if ($Phase -ceq 'prepare') {
    Invoke-PolicyApi "environments/$gate" PUT $policy | Out-Null
    $required = @(@{ name = 'main'; type = 'branch' })
    if ($windows) { $required += @{ name = 'v*'; type = 'tag' } }
    $existing = Invoke-PolicyApi "environments/$gate/deployment-branch-policies"
    foreach ($entry in @($existing.branch_policies)) {
        if (-not @($required | Where-Object { $_.name -ceq $entry.name -and $_.type -ceq $entry.type }).Count) {
            throw "Unexpected existing policy on $gate. Inspect it; this command will not delete it."
        }
    }
    foreach ($entry in $required) {
        if (-not @($existing.branch_policies | Where-Object { $_.name -ceq $entry.name -and $_.type -ceq $entry.type }).Count) {
            Invoke-PolicyApi "environments/$gate/deployment-branch-policies" POST $entry | Out-Null
        }
    }
} else {
    $workflows = if ($windows) { @('ci.yml', 'promote-alpha-release.yml') } else { @('windows-store-publish.yml', 'windows-store-flight-recovery.yml') }
    foreach ($workflow in $workflows) {
        foreach ($status in @('queued', 'in_progress', 'waiting', 'pending', 'requested')) {
            $runs = Invoke-PolicyApi "actions/workflows/$workflow/runs?status=$status&per_page=1"
            if ($runs.total_count -ne 0) { throw "Drain $workflow ($status) and pause release dispatch before cutover. No credential gate was changed." }
        }
    }
    $workflow = $workflows[0]
    $file = Invoke-PolicyApi "contents/.github/workflows/${workflow}?ref=main"
    $source = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($file.content))
    if (-not $source.Contains("environment: $gate") -or
        ($windows -and -not $source.Contains('needs: [change-classification, metadata, approve-stable-signing]')) -or
        (-not $windows -and -not $source.Contains('needs: [source, approve-production]'))) {
        throw 'Merge the stable-only approval workflow before removing any credential gate.'
    }
    if (-not $windows) {
        $recovery = Invoke-PolicyApi 'contents/.github/workflows/windows-store-flight-recovery.yml?ref=main'
        if (-not [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($recovery.content)).Contains('needs: approve-recovery')) {
            throw 'Merge the separate manual recovery approval before cutover.'
        }
    }
}
$readback = Invoke-PolicyApi "environments/$gate"
$rules = @($readback.protection_rules | Where-Object type -CEQ 'required_reviewers')
if ($rules.Count -ne 1 -or @($rules[0].reviewers).Count -ne 1 -or
    $rules[0].reviewers[0].type -cne 'Team' -or $rules[0].reviewers[0].reviewer.id -ne 16590423 -or
    $readback.can_admins_bypass -ne $false -or $rules[0].prevent_self_review -ne $policy.prevent_self_review) { throw 'Stable approval protection readback failed; no credential gate was changed.' }
if ($Phase -ceq 'cutover') {
    foreach ($name in $credentials) {
        $current = Invoke-PolicyApi "environments/$name"
        $body = @{
            reviewers = @(); wait_timer = 0; prevent_self_review = $false
            can_admins_bypass = $current.can_admins_bypass
            deployment_branch_policy = $current.deployment_branch_policy
        }
        Invoke-PolicyApi "environments/$name" PUT $body | Out-Null
        $updated = Invoke-PolicyApi "environments/$name"
        if (@($updated.protection_rules | Where-Object { $_.type -cin @('required_reviewers', 'wait_timer') }).Count) {
            throw "Credential policy readback failed for $name. Inspect GitHub before retrying."
        }
    }
}
Write-Host "Verified $Phase policy on $Repository. OIDC subjects, environment variables, and secrets were not changed."
