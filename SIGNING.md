# Signing the Windows executable

Sign the final PyInstaller executable before calculating release hashes or uploading assets. Windows Authenticode identifies the publisher and detects changes. [SmartScreen reputation](https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options) can still trigger warnings for new downloads.

## Free open source route

Review [SignPath Foundation eligibility](https://signpath.org/terms). Apply with the public repository, license information, bundled dependencies and native build changes. Expect project review, account security requirements and a controlled build and approval process. Approved projects use the Foundation's signing identity. Check the resulting publisher before documenting it.

## Microsoft Azure route

1. Check [pricing](https://azure.microsoft.com/en-us/products/artifact-signing/) and [region, identity and subscription requirements](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart). A Microsoft 365 login can access an authorized Azure subscription. Artifact Signing is billed separately.
2. Register Microsoft.CodeSigning, create an Artifact Signing account, complete identity validation and create a Public Trust certificate profile. Grant the signing identity the Artifact Signing Certificate Profile Signer role at profile scope.
3. Follow the [Microsoft integration instructions](https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-signing-integrations) for the x64 SDK SignTool, client tools, authentication and metadata.json. Set Endpoint to the account's regional endpoint, CodeSigningAccountName to your signing account and CertificateProfileName to the approved profile.
4. Run the following from the repository root with x64 SignTool on PATH and the environment variables pointing to the x64 signing DLL and metadata file. Timestamp every build.

```powershell
$file = Resolve-Path .\dist\1.0.1\BitNet-Backgammon.exe
signtool.exe sign /v /fd SHA256 /tr http://timestamp.acs.microsoft.com /td SHA256 /dlib $env:ARTIFACT_SIGNING_DLL /dmdf $env:ARTIFACT_SIGNING_METADATA $file.Path
if ($LASTEXITCODE) { throw 'Signing failed' }
signtool.exe verify /pa /v /tw $file.Path
if ($LASTEXITCODE) { throw 'Verification failed' }
$signature = Get-AuthenticodeSignature -LiteralPath $file.Path
if ($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate) { throw 'Invalid signature or missing timestamp' }
$signature.SignerCertificate.Subject
Get-FileHash -Algorithm SHA256 -LiteralPath $file.Path
```

Confirm the publisher and timestamp. Publish the verified file from that exact path with its new hash. Rebuilding or using the separate root copy will lose the signature.
