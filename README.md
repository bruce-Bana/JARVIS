# JARVIS

A local-first personal AI assistant for Windows and desktop. JARVIS is being rebuilt as a clean, modular Python application with a modern HUD, CLI fallback, local memory and optional AI providers.

## Foundation
- Python standard-library server and SQLite storage
- Responsive light-blue HUD with assistant orb, chat, quick actions and status panels
- Ollama local-model support
- Persistent notes and task list
- Local-only HTTP binding and per-launch session token
- Windows launcher and diagnostic command

## Run on Windows
1. Install Python 3.10+.
2. Optionally install Ollama and pull qwen2.5:3b.
3. Double-click start-jarvis.bat.
4. JARVIS opens its local dashboard.

Without Ollama, the dashboard, memory, tasks and built-in commands still work. Copy config.example.json to config.json to customise the model.

## Roadmap
- [x] Local HUD, orb, chat and status dashboard
- [x] SQLite memory and task foundation
- [x] Ollama adapter
- [ ] Specialist agents and tool orchestration
- [ ] Browser automation with approvals
- [ ] Document search / RAG
- [ ] Voice input, speech output and interruption
- [ ] Telegram and Android integrations
- [ ] Schedules, skills and plugin permissions
- [ ] Windows packaging and release builds

## Safety
JARVIS binds to loopback only. Do not expose its server to the public internet. Device, shell and browser actions must use explicit permission gates. Never commit API keys.

MIT licensed. See LICENSE.