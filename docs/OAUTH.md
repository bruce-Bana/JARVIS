# OAuth connections

OAuth is not one universal sign-in protocol for AI model access. Each service must explicitly support OAuth for installed/desktop apps and publish its own client ID, authorization endpoint, token endpoint and scopes.

JARVIS includes `oauth_pkce.py`, a generic Authorization Code + PKCE (S256) helper using a loopback redirect. It returns the provider token response to the calling process. The helper does not store tokens persistently in this initial version.

Example integration:

```python
from oauth_pkce import authorize

tokens = authorize({
    "client_id": "YOUR_PUBLIC_DESKTOP_CLIENT_ID",
    "authorization_url": "https://provider.example/oauth/authorize",
    "token_url": "https://provider.example/oauth/token",
    "scope": "the-provider-documented-scope",
    "redirect_port": 8769
})
access_token = tokens["access_token"]
```

Only use client IDs and endpoints issued or documented for your application by the provider. Do not copy private client IDs from another app, scrape browser profiles, extract subscription tokens from CLI tools, impersonate a first-party client, or circumvent service restrictions. If a provider only supports API keys, use its API-key integration instead.

The current helper supports authorization-code PKCE with a loopback redirect. Provider-specific consent, refresh, revocation and secure persistent storage still need an official provider integration. The access token is held by the calling process; do not print it, commit it, or send it to anyone.
