import os
import unittest
from unittest.mock import patch

from providers import ChatProvider, ProviderError, ProviderPool


class ProviderRouterTests(unittest.TestCase):
    def test_custom_provider_uses_env_key(self):
        with patch.dict(os.environ, {"JARVIS_TEST_KEY": "test-secret"}):
            pool = ProviderPool({"providers": [{
                "name": "test", "base_url": "https://example.invalid/v1",
                "model": "demo-model", "api_key_env": "JARVIS_TEST_KEY"
            }]})
        self.assertEqual(len(pool.providers), 1)
        self.assertEqual(pool.providers[0].api_key, "test-secret")

    def test_fallback_uses_next_provider_after_failure(self):
        config = {"providers": [
            {"name": "first", "base_url": "https://first.invalid/v1",
             "model": "m1", "api_key_env": "KEY_ONE", "priority": 1},
            {"name": "second", "base_url": "https://second.invalid/v1",
             "model": "m2", "api_key_env": "KEY_TWO", "priority": 2}
        ]}
        with patch.dict(os.environ, {"KEY_ONE":"one", "KEY_TWO":"two"}):
            pool = ProviderPool(config)
        calls = []
        def fake_chat(provider, messages):
            calls.append(provider.name)
            if provider.name == "first":
                raise ProviderError("temporary outage")
            return "fallback reply"
        with patch.object(ChatProvider, "chat", fake_chat):
            answer, name, model = pool.ask([{"role":"user","content":"hello"}])
        self.assertEqual((answer, name, model), ("fallback reply", "second", "m2"))
        self.assertEqual(calls, ["first", "second"])

    def test_no_key_does_not_add_custom_provider(self):
        with patch.dict(os.environ, {}, clear=True):
            pool = ProviderPool({"providers": [{
                "name":"empty", "base_url":"https://example.invalid/v1",
                "model":"demo", "api_key_env":"MISSING_KEY"
            }]})
        self.assertEqual(pool.providers, [])


if __name__ == "__main__":
    unittest.main()
