# Windows x64 installer

The Windows x64 installer is built by GitHub Actions on a Windows runner.

## Native desktop package

JARVIS installs as a native Windows desktop application. The package contains the main `JARVIS.exe` and the native `setup_wizard.exe`. The installer creates Start Menu and desktop shortcuts. No Python installation is required on the target PC.

The product has no HTML frontend, browser dashboard, Electron shell, webview, .bat or .cmd launcher.

## Smart component detection

After installation, the first-run **JARVIS Setup & Repair** window performs a read-only scan before making changes.

It detects:
1. Node.js 22+ already installed in the JARVIS private runtime.
2. A compatible system-wide Node.js 22+ runtime and its npm CLI.
3. Each official provider CLI independently: Gemini, GitHub Copilot, Codex and Claude Code.
4. Whether the managed provider entries exist in the user's JARVIS configuration.

When the user selects **Install missing components**, only missing items are installed. A compatible system Node.js is reused; JARVIS downloads its private Node.js 22 x64 runtime only when no compatible runtime exists. The official archive is checked against Node.js's SHA-256 manifest before extraction.

Existing provider packages with valid package manifests and entrypoints are skipped. Provider configuration is merged by provider key; custom provider entries, settings and disabled states are retained. Existing `%APPDATA%\JARVIS\.env`, config, official provider login state and local SQLite data are not overwritten or deleted.

Account sign-in is deliberately separate. The setup wizard opens official vendor login windows only when the user clicks **Connect accounts**. Re-running setup or upgrading JARVIS does not automatically launch login prompts.

## Installer behavior

- Per-user installation; no administrator privileges required.
- Existing installation directory is reused on upgrade.
- User credentials and settings are copied from examples only on first install, never overwritten.
- Start Menu and desktop shortcuts launch the full native app.
- Uninstall removes the installed application but does not remove the user's JARVIS profile, credentials or local data.

## Build

Run the **JARVIS Windows Installer** workflow from Actions or push a version tag. The workflow compiles and tests the Python source, packages the native application and setup wizard with PyInstaller, then compiles `installer/JARVIS.iss` with Inno Setup.

## Notes

- x64 Windows 10/11 only.
- Node.js and provider CLIs are installed only if missing.
- Internet access is required to download missing components.
- Provider account approval, subscription and billing decisions remain with the user.
- SmartScreen may show an unknown-publisher warning until the installer is code-signed.
- A successful CI build is not the same as testing the installer on every Windows PC.
