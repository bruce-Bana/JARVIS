import json, tempfile, unittest
from pathlib import Path

class ProjectSmokeTests(unittest.TestCase):
    def test_web_assets_exist(self):
        root=Path(__file__).resolve().parents[1]
        self.assertTrue((root/'jarvis.py').is_file())
        self.assertTrue((root/'web'/'index.html').is_file())
        self.assertTrue((root/'web'/'app.js').is_file())
        self.assertTrue((root/'web'/'style.css').is_file())
    def test_example_config_is_valid(self):
        root=Path(__file__).resolve().parents[1]
        cfg=json.loads((root/'config.example.json').read_text(encoding='utf-8'))
        self.assertEqual(cfg['name'],'JARVIS')
        self.assertIn('ollama_url',cfg)

if __name__=='__main__': unittest.main()
