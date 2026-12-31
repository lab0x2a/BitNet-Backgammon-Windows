$ErrorActionPreference = 'Stop'

function Assert-SigningEnvironment($Environment, $Branches) {
    $review = @($Environment.protection_rules | Where-Object type -eq 'required_reviewers')
    $rules = @($Branches.branch_policies)
    if ($Environment.name -cne 'signing' -or $review.Count -ne 1 -or
        !$review[0].reviewers -or !$Environment.deployment_branch_policy.custom_branch_policies -or
        $Branches.total_count -ne 1 -or $rules.Count -ne 1 -or
        $rules[0].type -ne 'branch' -or $rules[0].name -cne 'main') {
        throw 'Require reviewers and exactly one deployment branch (main) in signing. See SIGNING.md.'
    }
}

function Assert-SigningSettings {
    foreach ($key in 'AZURE_CLIENT_ID','AZURE_TENANT_ID','AZURE_SUBSCRIPTION_ID') {
        $value = [Environment]::GetEnvironmentVariable($key)
        if ($value -notmatch '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$' -or [guid]$value -eq [guid]::Empty) {
            throw "Missing or invalid $key in signing"
        }
    }
    if ($env:AZURE_SIGNING_ENDPOINT -cnotmatch '^https://[a-z0-9-]+\.codesigning\.azure\.net/?\z') {
        throw 'Set AZURE_SIGNING_ENDPOINT to the HTTPS regional endpoint shown in Azure'
    }
    foreach ($key in 'AZURE_SIGNING_ACCOUNT','AZURE_SIGNING_PROFILE') {
        if ([Environment]::GetEnvironmentVariable($key) -notmatch '^[a-z0-9][a-z0-9-]*\z') {
            throw "Missing or invalid $key in signing"
        }
    }
    if ($env:AZURE_SIGNING_SUBJECT -notmatch '^CN=.+\z' -or $env:AZURE_SIGNING_SUBJECT -match '[\r\n]') {
        throw 'Set AZURE_SIGNING_SUBJECT to the full verified certificate subject'
    }
}

function Assert-WindowsSignature($Signature, [string]$Subject) {
    if ([string]::IsNullOrWhiteSpace($Subject) -or $Signature.Status -ne 'Valid' -or
        $Signature.SignatureType -ne 'Authenticode' -or !$Signature.TimeStamperCertificate -or
        $Signature.SignerCertificate.Subject -cne $Subject) {
        throw 'Expected a trusted timestamped Authenticode signature from the approved publisher'
    }
}
