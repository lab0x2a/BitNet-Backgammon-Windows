# Security policy

## Report a vulnerability privately

[Report a vulnerability in BitNet Backgammon for Windows](https://github.com/lab0x2a/BitNet-Backgammon-Windows/security/advisories/new) using GitHub’s private reporting form. You can also open the repository’s **Security** tab and choose **Report a vulnerability**.

Please keep security details out of public issues, discussions and pull requests while the report is under review. Use the private report for follow-up questions and coordinate public disclosure there.

## What to include

- The affected game version, Windows version and whether you ran the executable or built from source.
- Where you obtained the build and, if available, its SHA-256 hash or source commit.
- What happened, what you expected and how the issue could affect another player.
- Minimal steps to reproduce the problem using a disposable test profile, if you can do so safely.

Please redact player names, personal file paths, chat messages and private game URLs. Player databases can contain game history and model replies. Do not attach real player databases, credentials, signing keys or model weights.

## Supported versions

The [latest stable Windows release](https://github.com/lab0x2a/BitNet-Backgammon-Windows/releases/latest) is the target for security fixes. Reports about older releases are welcome, especially if the issue may still affect current users. Backports to older releases are not guaranteed.

This policy covers the Windows launcher, local browser interface, bundled Core and native inference runtime, model download and verification, and release artifacts. If you suspect a shared component is involved, report it here and identify the component if known.

## Release integrity

Use the [official Windows releases](https://github.com/lab0x2a/BitNet-Backgammon-Windows/releases) and compare each download with the SHA-256 checksum in the release’s `SHA256SUMS.txt` or the matching README. If a checksum differs, stop before running the executable or loading the model. Include the download URL and the expected and observed hashes in your private report.

Starting with v1.3.1, check the official Windows executable for a valid Authenticode signature from **Lab 0x2A, LLC** and a trusted Microsoft timestamp. Follow the [verification instructions](README.md#install-and-launch). Earlier public releases are unsigned. If the signature is missing or invalid on v1.3.1 or later, stop and report it privately. Keep Windows security protections enabled.

## Other bugs

For gameplay bugs or feature requests without a security impact, use [GitHub Issues](https://github.com/lab0x2a/BitNet-Backgammon-Windows/issues).
