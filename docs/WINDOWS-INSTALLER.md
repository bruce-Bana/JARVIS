# Windows x64 installer

The Windows x64 installer is built by GitHub Actions on a Windows runner.

## Complete native desktop design

JARVIS launches directly into its full native Windows desktop workspace. The app contains Chat, Memory, Tasks, Providers and Settings pages. It uses Python/Tkinter native controls and SQLite local storage. There is no HTML, CSS, JavaScript frontend, browser dashboard, Electron, webview, terminal-first interface, .bat or .cmd launcher.

The installer packages one main `JARVIS.exe` desktop application plus the first-run setup wizard. The Start Menu and optional desktop shortcuts open the complete app, not a terminal or a floating-only utility.

## First-run automation

After installation, JARVIS opens its first-run native setup wizard. The wizard:
1. Fetches the official Node.js 22 Windows x64 archive from nodejs.org.
2. Verifies the downloaded archive against the official SHA-256 manifest before extraction.
3. Installs Node.js privately under `%APPDATA%\\JARVIS\\runtime\\node`.
4. Installs the official Gemini CLI, GitHub Copilot CLI, OpenAI Codex CLI and Anthropic Claude Code into the user's JARVIS profile.
5. Creates the provider priority configuration automatically.
6. Opens each vendor's official account sign-in flow in its own PowerShell window.
7. Lets the user launch the full JARVIS desktop application after sign-in.

The wizard does not need Python, winget, or administrator privileges. An internet connection is required. The user must approve OAuth, subscription and billing prompts in the provider's own sign-in flow.

## Build

Run the JARVIS Windows Installer workflow from Actions or push a version tag such as `v1.2.0`. The workflow compiles and tests the Python source, packages the complete native JARVIS app and setup wizard with PyInstaller, and compiles `installer/JARVIS.iss` with Inno Setup.

## Install

Run `JARVIS-Setup-x64.exe`. The installer is per-user by default and creates a Start Menu shortcut to JARVIS. Python is not required on the target PC.

## Notes

- The installer is x64 only and targets Windows 10/11.
- API keys are stored in `%APPDATA%\\JARVIS\\.env`.
- Provider CLI credentials remain managed by the official provider clients.
- SmartScreen may show an unknown-publisher warning until the installer is code-signed.
- A successful CI run is not the same as testing the installer on every Windows PC.
