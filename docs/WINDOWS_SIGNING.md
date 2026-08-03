# Windows signing for FigureCheck

Signing makes the app tamper-evident and identifies the publisher. It does not instantly remove every SmartScreen warning for a new app, but it is the correct path for sharing.

## What you need

1. A Windows code-signing certificate.
   - Easiest traditional route: buy an OV or EV code-signing certificate from a trusted certificate authority.
   - Microsoft route: use Azure Artifact Signing after identity validation.
2. Microsoft SignTool.
   - Install the Windows SDK if `signtool.exe` is not already on your computer.
3. A built Windows app folder, such as:
   - `output\FigureCheck-v<version>-windows`

## Sign with a PFX certificate

Set the password in your current terminal session:

```powershell
$env:FIGURECHECK_PFX_PASSWORD = "your-pfx-password"
```

Then run:

```powershell
.\scripts\sign_windows.ps1 -PfxPath "C:\path\to\certificate.pfx"
```

Or use the helper:

```bat
sign_windows.bat C:\path\to\certificate.pfx
```

## Sign with a certificate installed in Windows

If your certificate is installed in your Current User certificate store:

```powershell
.\scripts\sign_windows.ps1 -CertificateSubject "Your Publisher Name"
```

If you have exactly one valid code-signing certificate, this can also work:

```powershell
.\scripts\sign_windows.ps1
```

## What the script signs

The script signs all `.exe`, `.dll`, and `.pyd` files in the packaged app folder, then verifies the signatures.
It then rebuilds the release ZIP and SHA-256 checksum so the shared archive contains
the signed binaries.

## Timestamping

The script uses a timestamp server by default:

```text
http://timestamp.digicert.com
```

Timestamping matters because it lets Windows continue trusting the signature after the certificate expires, as long as the file was signed while the certificate was valid.

## Notes

- Keep the private key and PFX password secret.
- Do not commit a `.pfx` file to the project.
- For broad distribution, EV signing or Microsoft Artifact Signing usually builds reputation faster than a new OV certificate, but any new app may still need time/download reputation before SmartScreen becomes quiet.
