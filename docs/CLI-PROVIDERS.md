# Sign in with your AI provider accounts

JARVIS automatically installs and connects the official vendor clients during first-run setup.

## Included providers

| Provider | Installed package | Sign-in |
|---|---|---|
| Google Gemini | `@google/gemini-cli` | Select **Login with Google** in its terminal |
| GitHub Copilot | `@github/copilot` | Browser/device OAuth via `copilot login` |
| OpenAI Codex | `@openai/codex` | ChatGPT OAuth via `codex login` |
| Anthropic Claude | `@anthropic-ai/claude-code` | Start Claude Code and enter `/login` |

## Automatic setup

Run `JARVIS-Setup-x64.exe`. The installer launches the first-run wizard, which:

1. Downloads the official Node.js 22 Windows x64 archive.
2. Verifies its SHA-256 checksum against Node.js's published checksum manifest.
3. Extracts Node.js privately under `%APPDATA%\JARVIS\runtime\node`.
4. Installs all four official CLI packages under `%APPDATA%\JARVIS\npm`.
5. Resolves their package entry points and writes the provider configuration automatically.
6. Opens each provider's own sign-in window.

You do not need Python, Node.js, npm, winget, or administrator rights installed beforehand. An internet connection is required.

## Account approval

JARVIS can automate downloads, installation, configuration, and launching each login flow. It cannot approve OAuth consent, accept terms, bypass subscription requirements, or enter account passwords on your behalf. Complete the browser/device approval shown by each vendor. Claude Code may ask you to enter `/login` in its terminal.

These are official account sessions managed by the provider clients. JARVIS does not extract browser tokens, impersonate private vendor applications, or convert a subscription login into an unrelated API key.

## API-key providers

Additional API-key providers are detected automatically from `%APPDATA%\JARVIS\.env`. Add the keys you already own there; JARVIS adds matching configured providers to the same fallback pool. API-key billing and quotas remain governed by each provider.

## Execution safety

- Codex runs with an ephemeral session and read-only sandbox.
- Claude Code runs in plan permission mode.
- Gemini and Copilot keep their own tool permissions and approval policies.
- Provider priority and fallback are configured by the setup wizard.
- The generic PKCE helper is reserved for other services that explicitly support public desktop OAuth; it is not used to mint tokens for these four providers.
