# OAuth connections

OAuth is provider-specific. JARVIS supports two safe connection paths:

1. **Official vendor CLI sign-in** for Gemini, GitHub Copilot, OpenAI Codex and Anthropic Claude. JARVIS launches each installed CLI in non-interactive prompt mode; the vendor CLI owns OAuth, credential storage, refresh and account checks. See [CLI provider setup](CLI-PROVIDERS.md).
2. **Generic Authorization Code + PKCE** for other providers that explicitly issue public desktop OAuth credentials and expose a compatible OpenAI-style `/chat/completions` API.

## Generic OAuth adapter

The `oauth_pkce.py` helper uses a loopback callback and S256 PKCE. A custom provider can use `"auth_type": "oauth"` and supply official client settings in `config.json`:

```json
{
  "providers": [
    {
      "name": "official-oauth-model",
      "base_url": "https://api.provider.example/v1",
      "model": "provider-model-id",
      "auth_type": "oauth",
      "priority": 1,
      "enabled": true,
      "oauth": {
        "client_id": "YOUR_PUBLIC_DESKTOP_CLIENT_ID",
        "authorization_url": "https://provider.example/oauth/authorize",
        "token_url": "https://provider.example/oauth/token",
        "scope": "provider-documented-scope",
        "redirect_port": 8769
      }
    }
  ]
}
```

Only use client IDs, endpoints and scopes issued or documented for your application by the provider. Do not copy private client IDs from another app, scrape browser profiles, extract subscription tokens, impersonate a first-party client, or circumvent service restrictions.

The generic helper currently supports authorization-code PKCE for compatible endpoints. Provider-specific refresh, revocation and secure persistent token storage are not yet implemented; its access token is held in memory and you may need to sign in again after restarting JARVIS. Do not print it, commit it, or share it.

## Important distinction

The four vendor CLI integrations are not generic OAuth bearer tokens for their public REST APIs. For example, signing into Gemini CLI does not automatically create a Gemini Developer API key; Codex account login is consumed by Codex CLI; Claude Code plan sign-in is consumed by Claude Code; and Copilot CLI uses GitHub's own Copilot authorization and subscription checks. This separation is intentional and avoids unsupported token reuse.
