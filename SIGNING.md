# Windows release workflow

[Windows security and release](.github/workflows/windows.yml) runs automatically on pull requests and pushes to main. CodeQL checks the repository's Python, JavaScript, C++ and Actions code. Missing reports, failed scans, error-level findings and security severity of 7.0 or higher block the draft. PowerShell analyzer errors and failing Windows or board tests also block it. Review lower-severity alerts in the Security tab. These checks cover this repository, not every upstream binary. Dependabot monitors the Actions and Python build manifests.

**v1.3.0 exception.** The maintainer authorized publication of the tested unsigned Windows build while [Azure setup](https://github.com/lab0x2a/BitNet-Backgammon-Windows/issues/3) is in progress. The release includes GitHub provenance and hashes. Use a new version for the first signed build. The standard workflow below applies to future releases.

## Test a release

1. Set the same version in the launcher title in `app.py` and the page title in `board.html`. Push the reviewed changes to main.
2. Under **Actions → Windows security and release → Run workflow**, select **main** and **test**. The run builds from source on Windows and skips Azure signing. It creates an **unsigned draft** only. Never publish a test draft.
3. Check the run summary, compare SHA-256 hashes with the downloaded files and test the executable with a temporary profile. Verify GitHub provenance with the command below. Attestation identifies the build. Authenticode identifies the Windows publisher.

```powershell
gh attestation verify .\BitNet-Backgammon.exe --repo lab0x2a/BitNet-Backgammon-Windows
Get-FileHash .\BitNet-Backgammon.exe, .\weights.dat, .\Microsoft-MIT.txt
```

## Set up Azure Artifact Signing once

The owner must approve billing, choose the publisher identity, submit validation and review the full certificate subject. No credentials belong in chat or source control. The workflow uses short-lived GitHub OIDC tokens. It never needs a client secret or a PFX.

### Account and identity

1. In the [Azure portal](https://portal.azure.com), select the intended directory and subscription. Under **Subscriptions → Resource providers**, register `Microsoft.CodeSigning`. Check eligibility and billing before creating resources. For individual validation, check that the individual billing account's legal name and address match the ID. See [Microsoft's Public Trust quickstart](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart).
2. Open **Artifact Signing Accounts → Create**. Choose a resource group, region, available account name and Basic tier. Example values are `rg-windows-signing`, East US and `lab0x2asigning`. Confirm the actual charge before submitting. Copy the regional endpoint from Overview, for example `https://eus.codesigning.azure.net/` for East US.
3. Give the person submitting the application **Artifact Signing Identity Verifier** on the account. In **Identity validations**, start **Public Trust**, choose individual or organization as appropriate and complete Microsoft's review. Once approved, open **Certificate profiles → Create → Public Trust**. Choose the approved identity, use a dedicated profile such as `backgammon-windows`, keep Program Type at None and review the public subject, including any optional address fields. Use the exact approved full subject in Windows distinguished-name format. If available, inspect a downloaded public certificate with `(Get-PfxCertificate .\publisher.cer).Subject`. Never guess the subject or trust a failed build as its source.

### Workload identity

1. In **Microsoft Entra ID → App registrations → New registration**, create a single-tenant app for Windows signing, without a redirect URI. Save the application (client) ID and directory (tenant) ID. Find the service principal's object ID under **Enterprise applications**.
2. Under **App registrations → your app → Certificates & secrets → Federated credentials → Add credential**, use **Other issuer** to enter the exact values below. Name it `backgammon-windows-signing`. See [Microsoft's OIDC guide](https://learn.microsoft.com/en-us/azure/developer/github/connect-from-azure-openid-connect) and [GitHub subject formats](https://docs.github.com/en/actions/reference/security/oidc).

| Field | Value |
| --- | --- |
| Issuer | `https://token.actions.githubusercontent.com` |
| Subject | `repo:lab0x2a@242317338/BitNet-Backgammon-Windows@1518392339:environment:signing` |
| Audience | `api://AzureADTokenExchange` |

GitHub reports immutable IDs for this repository. Confirm the prefix with `gh api repos/lab0x2a/BitNet-Backgammon-Windows/actions/oidc/customization/sub`. Use separate identities and profile-scoped grants for other repositories.

3. Grant the service principal only **Artifact Signing Certificate Profile Signer** on this profile. In Azure Cloud Shell PowerShell, substitute the actual IDs and names in [Microsoft's role assignment](https://learn.microsoft.com/en-us/azure/artifact-signing/tutorial-assign-roles).

```powershell
$scope = '/subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.CodeSigning/codeSigningAccounts/<account>/certificateProfiles/<profile>'
az role assignment create --assignee-object-id '<enterprise-app-object-id>' --assignee-principal-type ServicePrincipal --role 'Artifact Signing Certificate Profile Signer' --scope $scope
```

### GitHub review gate

In [Settings → Environments](https://github.com/lab0x2a/BitNet-Backgammon-Windows/settings/environments), create `signing`. Enable **Required reviewers** with a trusted reviewer. Under **Deployment branches and tags**, select **Selected branches and tags** and add only the branch `main`. Protect changes to workflows on main. Review the commit before approving a deployment. Add these **environment variables** in `signing`.

| Variable | Value |
| --- | --- |
| AZURE_TENANT_ID | Directory ID |
| AZURE_CLIENT_ID | Application ID |
| AZURE_SUBSCRIPTION_ID | Signing subscription ID |
| AZURE_SIGNING_ENDPOINT | Regional HTTPS endpoint from the account |
| AZURE_SIGNING_ACCOUNT | Account name |
| AZURE_SIGNING_PROFILE | Approved Public Trust profile name |
| AZURE_SIGNING_SUBJECT | Owner-verified full certificate subject, including CN and all other fields |

## Prepare and verify a signed release

1. Run **Windows security and release** on main in **signed** mode. The workflow checks environment protections, scans, tests and build before the signing job. Approve the reviewed deployment. The [Microsoft signing action](https://github.com/Azure/artifact-signing-action) signs only the downloaded EXE using SHA-256 and an RFC 3161 timestamp. A missing setting, rejected request, invalid signature, absent timestamp or publisher mismatch stops the signed path.
2. The signed build gets its own **draft** under `vX.Y.Z-candidate-<run-id>-<attempt>`. Leave the unsigned test draft intact. The workflow attests the signed bytes, generates fresh SHA256SUMS.txt, checks the pinned model and license and compares every upload with GitHub's digest. Run **Verify packaged Windows game** with that successful release run ID within seven days. Require the signed artifact hash in the log to match the downloaded candidate.
3. Download the candidate assets to an empty directory. Run the checks below from that directory in PowerShell with GitHub CLI and the Windows SDK available. Compare the publisher with the approved subject and every hash with the draft and manifest. Use the exact source commit recorded by the signed workflow.

```powershell
$repo = 'lab0x2a/BitNet-Backgammon-Windows'
gh attestation verify .\BitNet-Backgammon.exe --repo $repo --signer-workflow "$repo/.github/workflows/windows.yml" --source-digest '<full-commit>'
if ($LASTEXITCODE) { throw 'Provenance failed' }
signtool.exe verify /pa /all /tw /v .\BitNet-Backgammon.exe
if ($LASTEXITCODE) { throw 'Signature or timestamp failed' }
(Get-AuthenticodeSignature .\BitNet-Backgammon.exe).SignerCertificate.Subject
Get-FileHash .\BitNet-Backgammon.exe, .\weights.dat, .\Microsoft-MIT.txt, .\SHA256SUMS.txt
```

4. Launch the exact downloaded EXE on the target laptop with existing Windows protections enabled. Verify the table opens and play with a temporary profile. If blocked, hold publication and inspect **Event Viewer → Applications and Services Logs → Microsoft → Windows → CodeIntegrity → Operational** for the blocked EXE or embedded component, policy and status. A valid signature cannot guarantee acceptance of every embedded component.
5. Only after all checks pass, retire the conflicting unsigned draft, retarget the verified candidate draft to the final version tag at the signed build's source commit, update release notes and README download links and publish the verified assets. Recheck public hashes. Any rebuild requires new signing, attestation and testing.
