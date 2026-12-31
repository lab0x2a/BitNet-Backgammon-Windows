# Windows release workflow

[Windows security and release](.github/workflows/windows.yml) runs automatically on pull requests and pushes to main. CodeQL checks the repository's Python, JavaScript, C++ and Actions code. Missing reports, failed scans, error-level findings and security severity of 7.0 or higher block the draft. PowerShell analyzer errors and failing Windows or board tests also block it. Review lower-severity alerts in the Security tab. These checks cover this repository, not every upstream binary. Dependabot monitors the Actions and Python build manifests.

## Test a release

1. Set the same version in the launcher title in `app.py` and the page title in `board.html`. Push the reviewed changes to main.
2. Under **Actions → Windows security and release → Run workflow**, select **main** and **test**. The run builds from source on Windows and skips SignPath. It creates an **unsigned draft** only. Never publish a test draft.
3. Check the run summary, compare SHA-256 hashes with the downloaded files and test the executable with a temporary profile. Verify GitHub provenance with the command below. Attestation identifies the build. Authenticode identifies the Windows publisher.

```powershell
gh attestation verify .\BitNet-Backgammon.exe --repo lab0x2a/BitNet-Backgammon-Windows
Get-FileHash .\BitNet-Backgammon.exe, .\weights.dat, .\Microsoft-MIT.txt
```

## Code signing policy

The signed workflow requires [SignPath](https://signpath.org/apply) enrollment. The integration does not imply approval or sponsorship. Disclose the patched upstream BitNet/llama.cpp build and embedded native components when applying. Review [Foundation requirements](https://signpath.org/terms), including MFA, project roles, approval and publication of the required signing policy before using its certificate.

- Connect the Windows repository to SignPath. Configure a GitHub Actions artifact containing one root-level `BitNet-Backgammon.exe`. Require product name **BitNet Backgammon**, the release version, Authenticode signing and a trusted timestamp.
- Create a GitHub environment named `signing` restricted to main. Require review before exposing credentials. Add `SIGNPATH_API_TOKEN` as an environment secret for a submitter with minimum permissions. Never put tokens or private keys in the repository or chat.
- Add environment variables `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`, `SIGNPATH_POLICY_SLUG`, `SIGNPATH_ARTIFACT_SLUG` and `SIGNPATH_SUBJECT`. Use the exact approved certificate subject for the last value. Follow the [SignPath action documentation](https://github.com/SignPath/github-action-submit-signing-request).
- After reviewing the test, remove its draft before reusing the same version. Dispatch **signed** from main. Review the source commit, build and signing request before approving. Missing credentials, rejected requests, timeouts, a mismatched publisher or an invalid or untimestamped signature stop the signed path. There is no unsigned fallback.

## Before publishing

Both paths generate a GitHub provenance attestation for the final executable. The workflow retrieves the unchanged model and license from `weights-v1`, checks pinned hashes, creates `SHA256SUMS.txt`, then compares each upload with GitHub's digest. An interrupted upload may leave an incomplete draft. Only proceed after the entire signed workflow succeeds.

Review the signed file, publisher, timestamp, native DLL behavior on a clean machine, release notes, tag target and checksums. Update the README links and hash for the actual distributed file. Publish the reviewed draft manually. Rebuilding changes the executable and requires another signature. Authenticode does not guarantee the absence of SmartScreen warnings.

## Alternative manual Azure signing

1. Check [pricing](https://azure.microsoft.com/en-us/products/artifact-signing/) and [region, identity and subscription requirements](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart). A Microsoft 365 login can access an authorized Azure subscription. Artifact Signing is billed separately.
2. Register Microsoft.CodeSigning, create an Artifact Signing account, complete identity validation and create a Public Trust certificate profile. Grant the signing identity the Artifact Signing Certificate Profile Signer role at profile scope.
3. Follow the [Microsoft integration instructions](https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-signing-integrations) for the x64 SDK SignTool, client tools, authentication and metadata.json. Set Endpoint to the account's regional endpoint, CodeSigningAccountName to your signing account and CertificateProfileName to the approved profile.
4. Run the following from the repository root with x64 SignTool on PATH and the environment variables pointing to the x64 signing DLL and metadata file. Timestamp every build.

```powershell
$file = Resolve-Path .\dist\BitNet-Backgammon.exe
signtool.exe sign /v /fd SHA256 /tr http://timestamp.acs.microsoft.com /td SHA256 /dlib $env:ARTIFACT_SIGNING_DLL /dmdf $env:ARTIFACT_SIGNING_METADATA $file.Path
if ($LASTEXITCODE) { throw 'Signing failed' }
signtool.exe verify /pa /v /tw $file.Path
if ($LASTEXITCODE) { throw 'Verification failed' }
$signature = Get-AuthenticodeSignature -LiteralPath $file.Path
if ($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate) { throw 'Invalid signature or missing timestamp' }
$signature.SignerCertificate.Subject
Get-FileHash -Algorithm SHA256 -LiteralPath $file.Path
```

Confirm the publisher and timestamp. Verify and attest the final signed file before distribution. A rebuild requires a new signature.
