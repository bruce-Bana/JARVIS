# JARVIS

A complete local-first **native Windows desktop assistant** with a full multi-page workspace, AI provider router, SQLite memory and task management. Designed for Windows 10/11 and modest hardware.

## Complete native desktop application

JARVIS launches directly into one full desktop window. It includes:
- **Chat workspace** with persistent conversation history and background AI requests.
- **Memory manager** to add, review and delete long-term notes stored locally.
- **Task manager** to create, complete, reopen and delete tasks.
- **Provider manager** to view connected AI providers and open private credential configuration.
- **Settings** with local storage information and data-folder access.
- Native Windows controls using Python Tkinter; no HTML, CSS, JavaScript frontend, browser dashboard, Electron, webview, terminal-first workflow, .bat or .cmd launchers.

## Install on Windows

Download JARVIS-Setup-x64.exe from the latest successful GitHub Actions artifact or GitHub Release. The installer creates a desktop shortcut to the complete JARVIS application and launches the first-run native setup wizard.

The wizard downloads the official Node.js 22 Windows x64 archive, verifies its SHA-256 checksum, installs a private copy under your user profile, installs the official provider CLIs, writes provider configuration, and opens vendor sign-in flows. Approve each account login in the provider's own sign-in window.

API-key providers are configured in %APPDATA%\JARVIS\.env. Optional local Ollama is detected when already running.

## Run from source

Install Python 3.10+ and run:

    python orb_gui.py

There is no terminal-mode product launcher. The desktop application is the primary and supported user experience.

## Provider aggregation

JARVIS uses one router, multiple provider endpoints, ordered fallback and short cooldowns for failed endpoints. Each provider's own API key and model ID are used. It does not bypass rate limits, scrape provider sessions or reuse another app's private credentials. Free-tier availability, quotas, model IDs and pricing can change; check the official provider dashboard.

See docs/PROVIDERS.md, docs/CLI-PROVIDERS.md, docs/OAUTH.md and docs/WINDOWS-INSTALLER.md.

## Safety

- Never commit .env or real API keys.
- Provider CLI credentials remain managed by their official clients.
- Shell, browser, device-control and other computer actions require explicit permission gates.
- JARVIS must not claim that it has completed a task unless the relevant tool confirms success.

## Tests

    python -m unittest discover -s tests -v

MIT licensed. See LICENSE.
