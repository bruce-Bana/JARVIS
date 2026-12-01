# JARVIS

A local-first **native Windows desktop assistant** with a full desktop workspace, multi-provider AI router, SQLite memory and task management. Designed for Windows 10/11 and modest hardware.

## Native desktop application

JARVIS launches directly into one native Windows application. It includes:
- **Chat workspace** with persistent conversation history and background AI requests.
- **Memory manager** for local long-term notes.
- **Task manager** for creating, completing and deleting tasks.
- **Provider manager** for configured AI clients and credential setup.
- **Settings** for local storage and application information.
- **Advanced foundations** for bounded multi-agent planning, local document retrieval, recurring prompt scheduling, declarative skills, permission-gated browser/desktop controls, and official Telegram/WhatsApp API adapters.
- Native Tkinter controls; no HTML frontend, browser dashboard, Electron, webview, .bat or .cmd launchers.

## Smart Windows installer

Run `JARVIS-Setup-x64.exe`. The installer is per-user and creates Start Menu and desktop shortcuts.

After installation, the native **JARVIS Setup & Repair** window performs a read-only component scan. It checks:
- Existing Node.js 22+ installations (private JARVIS runtime or system-wide).
- Each official provider CLI independently: Gemini, GitHub Copilot, OpenAI Codex and Claude Code.
- Whether the JARVIS provider configuration is present.

Choose **Install missing components** to add only missing runtime/CLI components. Existing working installations are skipped. If a suitable Node.js runtime is already installed, JARVIS reuses it instead of downloading another copy. If none is available, the setup downloads the official Node.js 22 x64 archive and verifies its SHA-256 checksum before extraction.

Provider configuration is merged rather than replaced. Existing custom providers, settings, API keys, provider logins and local conversation/memory/task data are preserved. Account sign-in windows are opened only when you explicitly choose **Connect accounts**; setup does not repeatedly trigger logins during upgrades.

The setup wizard uses the official provider clients. You must approve account sign-in, subscription and billing prompts yourself. An internet connection is required to install missing components.

API-key providers use `%APPDATA%\JARVIS\.env`. Optional Ollama is used when already running; it is not downloaded or reinstalled by the setup wizard.

## Run from source

Install Python 3.10+ and run:

    python orb_gui.py

The desktop application is the normal user experience. There is no terminal-first product launcher.

## Advanced capability status

The current advanced modules are local-first foundations, not a claim that every autonomous integration is production-complete. Document retrieval currently supports TXT, Markdown, RST, CSV and LOG files. Browser opening and optional desktop actions require a fresh approval; desktop automation needs optional `pyautogui`. Telegram and WhatsApp adapters require credentials from the official services; inbound webhook hosting and unattended message dispatch are not enabled. Skills are declarative prompt templates and do not execute downloaded code. Multi-agent orchestration makes bounded specialist passes through configured providers. Scheduled workflows store recurring prompts in SQLite.

## Provider routing

JARVIS routes requests across configured providers with ordered fallback and short cooldowns. Each provider's own API key or official CLI login is used. It does not bypass quotas or reuse another application's private credentials.

See `docs/PROVIDERS.md`, `docs/CLI-PROVIDERS.md`, `docs/OAUTH.md` and `docs/WINDOWS-INSTALLER.md`.

## Safety and data

- Never commit `.env` or real API keys.
- Provider CLI credentials remain managed by the official provider clients.
- Shell, browser, device-control and other computer actions require explicit permission gates.
- JARVIS must not claim an action succeeded unless the relevant tool confirms it.
- Upgrades do not delete the user's APPDATA configuration, credentials or local database.

## Tests

    python -m unittest discover -s tests -v

MIT licensed. See LICENSE.
