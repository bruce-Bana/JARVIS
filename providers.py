"""Unified multi-provider router for JARVIS with API-key and official OAuth connections."""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

PRESETS = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY", "gpt-4o-mini"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "llama-3.3-70b-versatile"),
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY", "llama-3.3-70b"),
    "google": ("https://generativelanguage.googleapis.com/v1beta/openai", "GOOGLE_API_KEY", "gemini-2.5-flash"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "openrouter/auto"),
    "together": ("https://api.together.xyz/v1", "TOGETHER_API_KEY", "meta-llama/Llama-3.3-70B-Instruct-Turbo"),
    "deepseek": ("https://api.deepseek.com/v1", "DEEPSEEK_API_KEY", "deepseek-chat"),
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY", "mistral-small-latest"),
    "fireworks": ("https://api.fireworks.ai/inference/v1", "FIREWORKS_API_KEY", "accounts/fireworks/models/llama-v3p3-70b-instruct"),
    "sambanova": ("https://api.sambanova.ai/v1", "SAMBANOVA_API_KEY", "Meta-Llama-3.3-70B-Instruct"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", "meta/llama-3.3-70b-instruct"),
    "perplexity": ("https://api.perplexity.ai", "PERPLEXITY_API_KEY", "sonar"),
    "ollama": ("http://127.0.0.1:11434/v1", "", "qwen2.5:3b"),
}


def load_dotenv(path):
    """Load per-user config first, then project-local .env; never overwrite process env."""
    candidates = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidates.append(os.path.join(appdata, "JARVIS", ".env"))
    candidates.append(path)
    for candidate in candidates:
        if not os.path.isfile(candidate):
            continue
        with open(candidate, encoding="utf-8-sig") as stream:
            for line in stream:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


class ProviderError(Exception):
    pass


class ChatProvider:
    def __init__(self, name, base_url, model, api_key="", timeout=90):
        self.name, self.base_url, self.model = name, base_url.rstrip("/"), model
        self.api_key, self.timeout = api_key, timeout

    def chat(self, messages):
        payload = {"model": self.model, "messages": messages, "stream": False}
        headers = {"Content-Type": "application/json", "User-Agent": "JARVIS/1.0"}
        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key
        req = urllib.request.Request(self.base_url + "/chat/completions",
            data=json.dumps(payload).encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as exc:
            detail = exc.read(500).decode("utf-8", "replace")
            raise ProviderError(f"{self.name}: HTTP {exc.code}: {detail}") from exc
        except (OSError, ValueError, KeyError, IndexError) as exc:
            raise ProviderError(f"{self.name}: {exc}") from exc


CLI_DEFAULTS = {
    "gemini_cli": ["gemini", "--output-format", "text", "-p"],
    "copilot_cli": ["copilot", "-p"],
    "codex_cli": ["codex", "exec", "--ephemeral", "--sandbox", "read-only", "--color", "never"],
    "claude_cli": ["claude", "--output-format", "text", "--permission-mode", "plan", "-p"],
}


class CLIProvider:
    """Call a vendor's installed official CLI; its own login flow owns its credentials."""
    def __init__(self, name, command, timeout=180):
        self.name, self.command, self.timeout = name, list(command), timeout
        self.model = "managed-by-provider-cli"

    def chat(self, messages):
        prompt = "\n\n".join(
            ("User: " if m["role"] == "user" else "Assistant: ") + m["content"]
            for m in messages if m["role"] in ("user", "assistant")
        )
        system = next((m["content"] for m in messages if m["role"] == "system"), "")
        if system:
            prompt = "System instructions: " + system + "\n\n" + prompt
        argv = self.command + [prompt]
        env = os.environ.copy()
        if os.name == "nt":
            appdata = os.environ.get("APPDATA")
            if appdata:
                # Provider commands use an absolute node.exe path. Add its directory
                # as well so child processes can find Node even when it is system-wide.
                runtime_dir = os.path.dirname(os.path.abspath(argv[0]))
                env["PATH"] = os.pathsep.join([
                    os.path.join(appdata, "JARVIS", "npm"),
                    runtime_dir,
                    os.path.join(appdata, "JARVIS", "runtime", "node"),
                    env.get("PATH", "")
                ])
            if argv[0].lower().endswith((".cmd", ".bat")):
                argv = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c"] + argv
        try:
            completed = subprocess.run(
                argv, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=self.timeout,
                check=False, shell=False, env=env
            )
        except OSError as exc:
            raise ProviderError(f"{self.name}: could not start the official CLI: {exc}") from exc
        except subprocess.TimeoutExpired as exc:
            raise ProviderError(f"{self.name}: CLI timed out after {self.timeout}s") from exc
        if completed.returncode:
            detail = (completed.stderr or completed.stdout or "CLI returned an error").strip()
            raise ProviderError(f"{self.name}: {detail[-1200:]}")
        answer = (completed.stdout or "").strip()
        if not answer:
            raise ProviderError(f"{self.name}: CLI returned empty output")
        return answer


class ProviderPool:
    """One model interface over many providers, with ordered fallback and cooldowns."""
    def __init__(self, config):
        self.config, self.providers, self.cooldowns = config, [], {}
        self.setup_errors = []
        load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
        configured = config.get("providers") or []
        if configured:
            for item in configured:
                if not item.get("enabled", True):
                    continue
                key = ""
                if item.get("auth_type") == "cli":
                    command = item.get("command") or CLI_DEFAULTS.get(item.get("name"))
                    if command:
                        self.providers.append(CLIProvider(item.get("name", "cli"), command,
                                                          int(item.get("timeout", 180))))
                    else:
                        self.setup_errors.append(f"{item.get('name','CLI')}: no CLI command configured")
                    continue
                if item.get("auth_type") == "oauth":
                    oauth_config = item.get("oauth") or {}
                    if not oauth_config:
                        self.setup_errors.append(f"{item.get('name','OAuth')}: missing OAuth settings")
                        continue
                    try:
                        from oauth_pkce import authorize
                        key = authorize(oauth_config).get("access_token", "")
                    except Exception as exc:
                        self.setup_errors.append(f"{item.get('name','OAuth')}: sign-in failed: {exc}")
                        continue
                else:
                    env_name = item.get("api_key_env", "")
                    key = os.environ.get(env_name, "") if env_name else ""
                if item.get("base_url") and item.get("model") and (key or item.get("allow_no_key")):
                    self.providers.append(ChatProvider(
                        item.get("name", "custom"), item["base_url"], item["model"], key))
        # API-key providers remain discoverable even when CLI account providers are configured.
        existing = {provider.name for provider in self.providers}
        for name, (url, env_name, default_model) in PRESETS.items():
            if name in existing:
                continue
            key = os.environ.get(env_name, "") if env_name else ""
            model = config.get(name + "_model", default_model)
            if name == "ollama":
                url = config.get("ollama_openai_url", url)
                model = config.get("model", model)
                # Add local Ollama only when its server is reachable.
                try:
                    with urllib.request.urlopen(url.rsplit("/v1", 1)[0] + "/api/tags", timeout=1):
                        self.providers.append(ChatProvider(name, url, model, key))
                except (OSError, urllib.error.URLError):
                    pass
            elif key and model:
                self.providers.append(ChatProvider(name, url, model, key))

    def ask(self, messages):
        if not self.providers:
            detail = "\n".join(self.setup_errors)
            raise ProviderError("No AI provider connected. Add API keys to .env or start Ollama. " + detail)
        errors, now = [], time.time()
        priorities = {x.get("name"): x.get("priority", 100)
                      for x in self.config.get("providers", [])}
        candidates = sorted(self.providers, key=lambda p: (
            self.cooldowns.get(p.name, 0) > now, priorities.get(p.name, 100)))
        for provider in candidates:
            if self.cooldowns.get(provider.name, 0) > now:
                continue
            try:
                answer = provider.chat(messages)
                self.cooldowns.pop(provider.name, None)
                return answer, provider.name, provider.model
            except ProviderError as exc:
                errors.append(str(exc))
                self.cooldowns[provider.name] = time.time() + 20
        raise ProviderError("All configured providers failed:\n" + "\n".join(errors))
