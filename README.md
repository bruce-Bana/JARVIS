# JARVIS

A local-first **native Windows desktop assistant** with a floating animated orb, SQLite memory and a unified AI provider router. Designed for Windows 10/11 and modest hardware.

## Native application — no web frontend

JARVIS uses Python with Tkinter for its desktop interface. The interface is rendered as native Windows desktop controls and a transparent animated orb. There is no HTML, CSS, JavaScript frontend, browser dashboard, Electron or webview. The project also contains no Windows batch (.bat) or command (.cmd) launchers.

## Features

- Floating, borderless animated particle orb with a transparent colour-key background.
- Click the orb to open the native chat panel; right-click and drag to move it.
- Native terminal interface and local diagnostic command.
- SQLite conversation history, persistent memories and tasks.
- Unified API provider pool with automatic fallback when a provider is down or rate-limited.
- Presets for OpenAI, Groq, Cerebras, Google Gemini, OpenRouter, Together, DeepSeek, Mistral, Fireworks, SambaNova, NVIDIA NIM, Perplexity and local Ollama.
- Custom OpenAI-compatible endpoints.
- Official CLI-backed account sign-in paths for Gemini, GitHub Copilot, OpenAI Codex and Anthropic Claude.
- Generic OAuth 2.0 Authorization Code + PKCE helper for services that officially support public desktop OAuth.

## Install on Windows

Download JARVIS-Setup-x64.exe from the latest GitHub Actions artifact or GitHub Release. The installer launches the first-run native setup wizard.

The wizard downloads the official Node.js 22 Windows x64 archive, verifies its SHA-256 checksum, installs a private copy under your user profile, installs the four official provider CLIs, writes provider configuration, and opens the vendor sign-in flows. It does not require Python, winget, or administrator access. You approve each account login in the provider's own sign-in window.

API-key providers are detected from %APPDATA%\\JARVIS\\.env and added to the same fallback pool. Optional local Ollama is detected when already running.

## Run from source

Install Python 3.10+ and run:

    python orb_gui.py

Terminal mode:

    python jarvis_multi.py

Diagnostics:

    python jarvis_multi.py --doctor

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