# OAuth connections

OAuth is not one universal sign-in protocol for AI model access. Each service must explicitly support OAuth for installed/desktop apps and publish its own public-client ID, authorization endpoint, token endpoint and scopes.

JARVIS includes `oauth_pkce.py`, a generic Authorization Code + PKCE (S256) helper using a loopback redirect. The provider router can invoke it for a custom provider configured with `"auth_type": "oauth"`. On JARVIS startup, the provider's consent page opens; after consent, its access token is held in memory for that run.

Example `config.json` provider entry (replace every example value with the provider's official published values):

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
        "scope": "the-provider-documented-scope",
        "redirect_port": 8769
      }
    }
  ]
}
```

The API must also expose an OpenAI-compatible `/chat/completions` endpoint. If it uses a different protocol, it needs a provider-specific adapter.

Only use client IDs and endpoints issued or documented for your application by the provider. Do not copy private client IDs from another app, scrape browser profiles, extract subscription tokens from CLI tools, impersonate a first-party client, or circumvent service restrictions. If a provider only supports API keys, use its API-key integration instead.

This first OAuth implementation supports authorization-code PKCE with a loopback redirect. Provider-specific consent, refresh, revocation and secure persistent token storage are not yet implemented; the access token is held in memory and you may need to sign in again after restarting JARVIS. Do not print it, commit it, or send it to anyone.
