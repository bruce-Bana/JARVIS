# Windows x64 installer

The Windows x64 installer is built by GitHub Actions on a Windows runner.

## Native desktop design

The installed application uses Python/Tkinter native Windows UI. It has no HTML, CSS, JavaScript frontend, browser dashboard, Electron or webview. No batch or command-script launchers are shipped. The orb, setup wizard and terminal are standalone executables.

## First-run automation

After installation, JARVIS opens its first-run native setup wizard. The wizard:
1. Fetches the official Node.js 22 Windows x64 archive from nodejs.org.
2. Verifies the downloaded archive against the official SHA-256 manifest before extraction.
3. Installs Node.js privately under %APPDATA%\\JARVIS\\runtime\\node.
4. Installs the official Gemini CLI, GitHub Copilot CLI, OpenAI Codex CLI and Anthropic Claude Code into the user's JARVIS profile.
5. Creates the provider priority configuration automatically.
6. Opens each vendor's official account sign-in flow in its own PowerShell window.
7. Lets the user launch the native JARVIS orb after sign-in.

The wizard does not need Python, winget, or administrator privileges. An internet connection is required. The user must approve OAuth, subscription and billing prompts in the provider's own sign-in flow.

## Build

Run the JARVIS Windows Installer workflow from Actions or push a version tag such as v1.1.0. The workflow compiles and tests the Python source, packages the native orb, terminal and setup wizard with PyInstaller, and compiles installer/JARVIS.iss with Inno Setup.

## Install

Run JARVIS-Setup-x64.exe. The installer is per-user by default and creates Start Menu shortcuts. Python is not required on the target PC.

## Notes

- The installer is x64 only and targets Windows 10/11.
- API keys are stored in %APPDATA%\\JARVIS\\.env.
- Provider CLI credentials remain managed by the official provider clients.
- SmartScreen may show an unknown-publisher warning until the installer is code-signed.
- A successful CI run is not the same as testing the installer on every Windows PC.