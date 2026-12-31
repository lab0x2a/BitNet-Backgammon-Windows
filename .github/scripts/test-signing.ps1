$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/signing.ps1"

function Assert-Rejected([scriptblock]$Check) {
    try { & $Check } catch { return }
    throw "Unexpected acceptance of $Check"
}

$gate = @{name='signing'; protection_rules=@(@{type='required_reviewers'; reviewers=@('test')})
    deployment_branch_policy=@{custom_branch_policies=$true}}
$branches = @{total_count=1; branch_policies=@(@{name='main';type='branch'})}
Assert-SigningEnvironment $gate $branches
Assert-Rejected { Assert-SigningEnvironment $null $branches }
Assert-Rejected { Assert-SigningEnvironment $gate @{total_count=2} }
$branches.branch_policies[0].type = 'tag'
Assert-Rejected { Assert-SigningEnvironment $gate $branches }
$gate.protection_rules = @()
$branches.branch_policies[0].type = 'branch'
Assert-Rejected { Assert-SigningEnvironment $gate $branches }

$settings = @{
    AZURE_CLIENT_ID=[guid]::NewGuid().ToString()
    AZURE_TENANT_ID=[guid]::NewGuid().ToString()
    AZURE_SUBSCRIPTION_ID=[guid]::NewGuid().ToString()
    AZURE_SIGNING_ENDPOINT='https://eus.codesigning.azure.net/'
    AZURE_SIGNING_ACCOUNT='test-account'
    AZURE_SIGNING_PROFILE='test-profile'
    AZURE_SIGNING_SUBJECT='CN=Test Only'
}
foreach ($key in $settings.Keys) { [Environment]::SetEnvironmentVariable($key,$settings[$key]) }
Assert-SigningSettings
foreach ($key in $settings.Keys) {
    [Environment]::SetEnvironmentVariable($key,$null)
    Assert-Rejected { Assert-SigningSettings }
    [Environment]::SetEnvironmentVariable($key,$settings[$key])
}
$env:AZURE_SIGNING_ENDPOINT='https://eus.codesigning.azure.net.example.org'
Assert-Rejected { Assert-SigningSettings }
$sig = @{Status='Valid';SignatureType='Authenticode';SignerCertificate=@{Subject='CN=Test Only'};TimeStamperCertificate=$true}
Assert-WindowsSignature $sig 'CN=Test Only'
Assert-Rejected { Assert-WindowsSignature $sig 'CN=Different' }
$sig.TimeStamperCertificate=$null
Assert-Rejected { Assert-WindowsSignature $sig 'CN=Test Only' }
$sig.TimeStamperCertificate=$true
$sig.Status='NotSigned'
Assert-Rejected { Assert-WindowsSignature $sig 'CN=Test Only' }
'Offline signing checks passed'
