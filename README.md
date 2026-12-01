# JARVIS

A local-first personal desktop assistant with a floating animated orb, SQLite memory and a unified AI provider router. Designed for Windows 10/11 and modest hardware.

## New in this build
- Floating, borderless animated particle orb with a transparent colour-key background on Windows.
- Click the orb to open the chat panel; right-click and drag to move it.
- Unified API provider pool with automatic fallback when a provider is down or rate-limited.
- Presets for OpenAI, Groq, Cerebras, Google Gemini (OpenAI-compatible), OpenRouter, Together, DeepSeek, Mistral, Fireworks, SambaNova, NVIDIA NIM, Perplexity and local Ollama.
- Custom OpenAI-compatible endpoints.
- Official CLI-backed account sign-in paths for Google Gemini, GitHub Copilot, OpenAI Codex and Anthropic Claude (vendor CLIs own OAuth and credential storage).
- Generic OAuth 2.0 Authorization Code + PKCE helper for other services that officially support public desktop OAuth.
- Existing browser HUD, local-only server, SQLite memory and tasks remain available.

## Run on Windows
For the packaged Windows installer, download `JARVIS-Setup-x64.exe` from the latest GitHub Actions artifact or Release. The installer launches the first-run setup wizard automatically.

The wizard downloads the latest official Node.js LTS Windows archive, verifies its SHA-256 checksum, installs a private copy under your user profile, installs all four official provider CLIs, writes the provider configuration, and opens the vendor sign-in flows. It does not require Python, winget, or administrator access. You approve each account login in the provider's own browser/terminal window.

API-key providers are also detected from `%APPDATA%\JARVIS\.env`; they are added to the same fallback pool automatically. Optional local Ollama is detected when already running.

For source/developer mode, install Python 3.10+ and run `start-orb.bat`, `start-jarvis.bat`, or `start-cli.bat` as appropriate.

## Provider aggregation
JARVIS uses a FreeLLMAPI-style aggregator pattern: one router, multiple provider endpoints, ordered fallback and short cooldowns for failed endpoints. Each provider's own API key and model ID are used. It does not bypass rate limits, scrape provider sessions or reuse another app's private credentials. Free-tier availability, quotas, model IDs and pricing can change; check the official provider dashboard.

See [docs/PROVIDERS.md](docs/PROVIDERS.md) for API setup, [docs/CLI-PROVIDERS.md](docs/CLI-PROVIDERS.md) for the four vendor sign-in integrations, [docs/OAUTH.md](docs/OAUTH.md) for OAuth requirements, and [docs/WINDOWS-INSTALLER.md](docs/WINDOWS-INSTALLER.md) for the Windows installer.

## OAuth support
OAuth is provider-specific. For Gemini, Copilot, Codex and Claude, JARVIS invokes their official installed CLIs and leaves sign-in and token handling to those clients. Other providers can use the generic PKCE helper where public desktop OAuth is documented. JARVIS does not extract tokens from installed apps or impersonate private clients.

## Safety
- Never commit `.env` or real API keys.
- The browser server binds to 127.0.0.1 only; do not expose it publicly.
- OAuth tokens are sensitive; the generic helper returns them to the calling process and does not persist them.
- Shell, browser, device-control and other computer actions must use explicit permission gates before they are enabled.

## Tests
```powershell
python -m unittest discover -s tests -v
```

MIT licensed. See [LICENSE](LICENSE).
