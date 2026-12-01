import json
import unittest
from pathlib import Path


class ProjectSmokeTests(unittest.TestCase):
    def test_native_application_files_exist(self):
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "jarvis.py").is_file())
        self.assertTrue((root / "orb_gui.py").is_file())
        self.assertTrue((root / "jarvis_multi.py").is_file())
        app = (root / "orb_gui.py").read_text(encoding="utf-8")
        for feature in ("def _page_chat", "def _page_memory", "def _page_tasks", "def _page_providers", "def _page_settings"):
            self.assertIn(feature, app)
        self.assertIn("class JarvisApp", app)
        setup = (root / "setup_wizard.py").read_text(encoding="utf-8")
        for feature in ("def detect_components", "def install_missing", "def merge_provider_config"):
            self.assertIn(feature, setup)
        self.assertIn("already installed. Skipping.", setup)
        self.assertIn("def launch_login_windows", setup)
        self.assertIn("Existing settings and custom providers were preserved.", setup)

    def test_project_has_no_web_or_batch_frontend(self):
        root = Path(__file__).resolve().parents[1]
        forbidden = {".html", ".htm", ".bat", ".cmd"}
        found = [
            path.relative_to(root).as_posix()
            for path in root.rglob("*")
            if path.is_file() and path.suffix.lower() in forbidden
            and ".git" not in path.parts
        ]
        self.assertEqual(found, [])

    def test_example_config_is_valid(self):
        root = Path(__file__).resolve().parents[1]
        cfg = json.loads((root / "config.example.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["name"], "JARVIS")
        self.assertIn("ollama_url", cfg)


if __name__ == "__main__":
    unittest.main()
