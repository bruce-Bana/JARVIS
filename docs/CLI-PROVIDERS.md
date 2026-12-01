# Sign in with your AI provider accounts

JARVIS can call the official vendor command-line clients as local model backends. This reuses each vendor's own sign-in, subscription checks, credential cache, and usage rules. JARVIS launches the installed CLI and sends it the prompt; it does not extract or store vendor OAuth tokens.

## Supported account sign-in routes

| Provider | Official sign-in | JARVIS execution mode | Requirement |
|---|---|---|---|
| Google Gemini | Run \`gemini\`, choose **Login with Google** | \`gemini -p ...\` | Gemini CLI and an eligible Google account / project where required |
| GitHub Copilot | Run \`copilot\` and complete its browser or device OAuth flow | \`copilot -p ...\` | Copilot plan and CLI access enabled |
| OpenAI Codex | Run \`codex login\` and choose ChatGPT sign-in | \`codex exec ...\` | Codex CLI and an eligible ChatGPT/Codex account |
| Anthropic Claude | Run \`claude\`, then \`/login\` | \`claude -p ...\` | Claude Code access through a paid Claude plan, or configure an Anthropic API key |

These are official CLI account sessions, not four generic OAuth tokens that JARVIS can exchange at each provider's REST API. Each CLI retains its own credentials. JARVIS does not impersonate private first-party applications or bypass subscription, quota, or billing rules.

## Install and sign in

Install each official CLI you intend to use, then sign in once in its own terminal:

\`\`\`powershell
gemini
copilot
codex login
claude
\`\`\`

For Claude Code, enter \`/login\` at its prompt if it asks you to authenticate. These CLI tools are separate installations and are not bundled in the JARVIS Windows installer.

## Configure JARVIS

Edit \`%APPDATA%\\JARVIS\\config.json\` and add a \`providers\` array. Enable only the clients you have installed and authenticated:

\`\`\`json
{
  "providers": [
    { "name": "gemini_cli", "auth_type": "cli", "enabled": true, "priority": 1 },
    { "name": "copilot_cli", "auth_type": "cli", "enabled": true, "priority": 2 },
    { "name": "codex_cli", "auth_type": "cli", "enabled": true, "priority": 3 },
    { "name": "claude_cli", "auth_type": "cli", "enabled": true, "priority": 4 }
  ]
}
\`\`\`

The provider pool tries enabled providers in priority order and falls back if a CLI is missing or returns an error. You can also add ordinary API-key providers to the same array using \`base_url\`, \`model\`, and \`api_key_env\`. If you configure a \`providers\` array, it becomes the explicit provider list; add every provider you want to use.

## Safety and limitations

- CLI tools are optional external programs. The JARVIS installer does not install or update them.
- Codex is launched with a read-only sandbox and ephemeral session.
- Claude Code is launched in plan permission mode.
- Gemini and Copilot CLIs may have their own tool capabilities and approval settings; do not treat this provider bridge as a computer-control permission grant.
- Each vendor may impose separate quotas, subscription requirements, geographic availability and terms.
- API-key providers remain available through the existing .env settings.
- The generic OAuth PKCE helper in \`oauth_pkce.py\` remains for third-party providers that issue public desktop OAuth credentials and expose a compatible API. It is not used to mint vendor tokens for these four services.
