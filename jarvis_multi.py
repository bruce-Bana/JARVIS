"""Multi-provider Brain adapter for the native JARVIS desktop application."""
import os
import time
import jarvis
from providers import ProviderPool, ProviderError

class MultiBrain(jarvis.Brain):
    def __init__(self, config, store):
        super().__init__(config, store)
        self.pool = ProviderPool(config)

    def ask(self, prompt):
        low = prompt.strip().lower()
        # Keep all existing local, no-model commands and SQLite memory behaviour.
        if (low in ("help", "/help", "time", "what time is it", "status", "system status",
                    "memories", "show memories") or low.startswith(("remember ", "forget "))):
            return super().ask(prompt)
        self.s.query("INSERT INTO messages(role,content,at) VALUES(?,?,?)",
                     ("user", prompt, time.time()))
        history = self.s.query("SELECT role,content FROM messages ORDER BY id DESC LIMIT 16",
                               fetch=True)[::-1]
        messages = [{"role":"system","content":
                     "You are JARVIS, a capable concise personal desktop assistant. "
                     "Be accurate, clear and honest. Never claim to have performed an action "
                     "unless a connected tool confirms it. You can answer questions but cannot "
                     "control the computer unless a permitted tool is implemented."}]
        messages.extend({"role": role, "content": content} for role, content in history)
        try:
            answer, provider, model = self.pool.ask(messages)
        except ProviderError as exc:
            answer = str(exc) + "\nAdd provider keys to .env or start Ollama."
            provider, model = "offline", ""
        self.c["active_provider"] = provider
        self.c["active_model"] = model
        self.s.query("INSERT INTO messages(role,content,at) VALUES(?,?,?)",
                     ("assistant", answer, time.time()))
        return answer

# Runtime resolves jarvis.Brain at construction time, so replace the adapter cleanly.
jarvis.Brain = MultiBrain

def create_runtime():
    return jarvis.Runtime(jarvis.config())

def main():
    from orb_gui import main as desktop_main
    desktop_main()

if __name__ == "__main__":
    main()
