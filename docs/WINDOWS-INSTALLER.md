# Windows x64 installer

The Windows x64 installer is built by GitHub Actions on a Windows runner.

## First-run automation
After installation, JARVIS opens its first-run setup wizard. The wizard:
1. Fetches the current official Node.js 22 Windows x64 archive from nodejs.org (compatible with the Copilot CLI requirement).
2. Verifies the downloaded archive against the official SHA-256 manifest before extraction.
3. Installs Node.js privately under `%APPDATA%\JARVIS\runtime\node`; it does not require a machine-wide runtime install.
4. Installs the official Gemini CLI, GitHub Copilot CLI, OpenAI Codex CLI and Anthropic Claude Code into the user's JARVIS profile.
5. Creates the provider priority configuration automatically.
6. Opens each vendor's official account sign-in flow in its own terminal.
7. Lets the user launch the JARVIS orb after the sign-in windows are opened.

The wizard does not need Python, winget, or administrator privileges. An internet connection is required. It does not silently authenticate or accept account permissions on the user's behalf: the user must approve OAuth, subscription and any billing prompts in the provider's own flow.

## Build it
- Run the **JARVIS Windows Installer** workflow from the Actions tab, or push a version tag such as `v1.0.0`.
- The workflow compiles and tests the Python source, packages the orb, dashboard/CLI and setup wizard with PyInstaller, and compiles `installer/JARVIS.iss` with Inno Setup.
- Manual workflow runs publish a downloadable Actions artifact. Version tags additionally attach the installer to a GitHub Release.

## Install
Run `JARVIS-Setup-x64.exe`. The installer is per-user by default and creates Start Menu shortcuts. Python is not required on the target PC.

## Notes
- The installer is x64 only and targets Windows 10/11.
- API keys are stored in `%APPDATA%\JARVIS\.env`, never embedded in the installer or committed to Git.
- Provider CLI credentials remain managed by the official provider clients.
- SmartScreen may show an unknown-publisher warning until the installer is code-signed. This build is not signed.
- A successful CI run is not the same as testing the installer on every Windows PC; verify it on a clean Windows 10/11 x64 machine.
