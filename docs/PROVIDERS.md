# AI provider hub

JARVIS uses a single router and fallback chain. Add one or more provider API keys to a local `.env` file beside `providers.py`. The router tries the configured endpoints in order and moves to the next endpoint if a request fails. A failed endpoint is cooled down for 20 seconds.

## Preset providers

| Provider | Environment variable | Default model |
|---|---|---|
| OpenAI | OPENAI_API_KEY | gpt-4o-mini |
| Groq | GROQ_API_KEY | llama-3.3-70b-versatile |
| Cerebras | CEREBRAS_API_KEY | llama-3.3-70b |
| Google Gemini (OpenAI-compatible API) | GOOGLE_API_KEY | gemini-2.5-flash |
| OpenRouter | OPENROUTER_API_KEY | openrouter/auto |
| Together | TOGETHER_API_KEY | meta-llama/Llama-3.3-70B-Instruct-Turbo |
| DeepSeek | DEEPSEEK_API_KEY | deepseek-chat |
| Mistral | MISTRAL_API_KEY | mistral-small-latest |
| Fireworks | FIREWORKS_API_KEY | accounts/fireworks/models/llama-v3p3-70b-instruct |
| SambaNova | SAMBANOVA_API_KEY | Meta-Llama-3.3-70B-Instruct |
| NVIDIA NIM | NVIDIA_API_KEY | meta/llama-3.3-70b-instruct |
| Perplexity | PERPLEXITY_API_KEY | sonar |
| Ollama | local | qwen2.5:3b |

Provider model IDs, endpoint availability, free quotas and prices can change. Check each provider's official dashboard before use. Free tiers are not guaranteed and JARVIS does not bypass provider quotas or rate limits.

## Custom providers

Add a `providers` array to `config.json` to define custom OpenAI-compatible endpoints:

```json
{
  "providers": [
    {
      "name": "my-provider",
      "base_url": "https://api.example.com/v1",
      "model": "model-name",
      "api_key_env": "MY_PROVIDER_API_KEY",
      "priority": 1,
      "enabled": true
    }
  ]
}
```

When a custom `providers` list is present, it is used as the configured list. Put every endpoint you want JARVIS to try in that array. API keys are read from environment variables, never stored in the JSON configuration.

The router currently targets OpenAI-compatible `/chat/completions` APIs. Anthropic-native Messages APIs and Gemini-native endpoints need their respective adapters; use a provider's documented OpenAI-compatible endpoint where available.
