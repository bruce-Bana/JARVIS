"""First-run Windows setup: provision a private Node runtime and official AI CLIs."""
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import urllib.request
import zipfile
from pathlib import Path
from tkinter import messagebox, ttk

USER_DIR = Path(os.environ.get("APPDATA", str(Path.home() / "AppData/Roaming"))) / "JARVIS"
RUNTIME_DIR = USER_DIR / "runtime"
NODE_HOME = RUNTIME_DIR / "node"
NPM_BIN = USER_DIR / "npm"

PROVIDERS = [
    ("Google Gemini", "gemini_cli", "gemini", "gemini"),
    ("GitHub Copilot", "copilot_cli", "copilot", "copilot login"),
    ("OpenAI Codex", "codex_cli", "codex", "codex login"),
    ("Anthropic Claude", "claude_cli", "claude", "claude"),
]
NPM_PACKAGES = [
    ("@google/gemini-cli", "gemini"),
    ("@github/copilot", "copilot"),
    ("@openai/codex", "codex"),
    ("@anthropic-ai/claude-code", "claude"),
]


def log_download(message, log):
    log(message)


def install_private_node(log):
    USER_DIR.mkdir(parents=True, exist_ok=True)
    if (NODE_HOME / "node.exe").exists() and (NODE_HOME / "node_modules/npm/bin/npm-cli.js").exists():
        log("JARVIS private Node.js runtime is already installed.")
        return
    log("Checking the latest official Node.js LTS release…")
    request = urllib.request.Request("https://nodejs.org/dist/index.json",
                                     headers={"User-Agent": "JARVIS-Setup/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        releases = json.loads(response.read().decode("utf-8"))
    release = next((item for item in releases
                    if item.get("version", "").startswith("v22.") and item.get("lts")), None)
    if not release:
        release = next((item for item in releases
                        if item.get("version", "").startswith("v22.")), None)
    if not release:
        raise RuntimeError("Could not find a supported official Node.js 22 release.")
    version = release["version"]
    archive = f"node-{version}-win-x64.zip"
    base = f"https://nodejs.org/dist/{version}/"
    with urllib.request.urlopen(base + "SHASUMS256.txt", timeout=30) as response:
        checksums = response.read().decode("utf-8")
    expected = next((line.split()[0] for line in checksums.splitlines()
                     if line.split()[-1:] == [archive]), None)
    if not expected:
        raise RuntimeError("Official Node.js checksum was not found for " + archive)
    zip_path = Path(tempfile.gettempdir()) / archive
    log("Downloading official Node.js " + version + " runtime…")
    digest = hashlib.sha256()
    with urllib.request.urlopen(base + archive, timeout=60) as response, open(zip_path, "wb") as output:
        while True:
            block = response.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
            output.write(block)
    if digest.hexdigest().lower() != expected.lower():
        zip_path.unlink(missing_ok=True)
        raise RuntimeError("Node.js archive checksum verification failed.")
    log("Verified Node.js SHA-256. Installing privately for this Windows user…")
    extract_root = RUNTIME_DIR / "extract"
    if extract_root.exists():
        shutil.rmtree(extract_root)
    extract_root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive_file:
        archive_file.extractall(extract_root)
    zip_path.unlink(missing_ok=True)
    extracted = next(extract_root.glob("node-*-win-x64"), None)
    if not extracted:
        raise RuntimeError("The verified Node.js archive had an unexpected layout.")
    if NODE_HOME.exists():
        shutil.rmtree(NODE_HOME)
    extracted.rename(NODE_HOME)
    shutil.rmtree(extract_root, ignore_errors=True)
    log("Node.js " + version + " is ready. No system-wide installation or administrator access was needed.")


def build_environment():
    env = os.environ.copy()
    env["PATH"] = os.pathsep.join([str(NPM_BIN), str(NODE_HOME), env.get("PATH", "")])
    env["NPM_CONFIG_PREFIX"] = str(NPM_BIN)
    env["npm_config_ignore_scripts"] = "false"
    return env


def command_path(name):
    env_path = os.pathsep.join([str(NPM_BIN), str(NODE_HOME), os.environ.get("PATH", "")])
    return shutil.which(name, path=env_path)


def install_providers(log):
    USER_DIR.mkdir(parents=True, exist_ok=True)
    NPM_BIN.mkdir(parents=True, exist_ok=True)
    install_private_node(log)
    node = NODE_HOME / "node.exe"
    npm_cli = NODE_HOME / "node_modules/npm/bin/npm-cli.js"
    if not node.exists() or not npm_cli.exists():
        raise RuntimeError("The private Node.js runtime is incomplete.")
    env = build_environment()
    for package, binary in NPM_PACKAGES:
        if command_path(binary):
            log(binary + " is already installed.")
            continue
        log("Installing official provider CLI " + package + "…")
        result = subprocess.run(
            [str(node), str(npm_cli), "install", "--global", "--prefix", str(NPM_BIN), package],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=1800, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        if result.stdout:
            log(result.stdout[-2500:])
        if result.stderr:
            log(result.stderr[-2500:])
        if result.returncode:
            raise RuntimeError("Could not install " + package + ". " +
                               (result.stderr or result.stdout)[-1200:])
        if not command_path(binary):
            raise RuntimeError(package + " installed but its command shim was not found.")
    config_path = USER_DIR / "config.json"
    config = {}
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            config = {}
    config["providers"] = [
        {"name": key, "auth_type": "cli", "enabled": True, "priority": index + 1}
        for index, (_, key, _, _) in enumerate(PROVIDERS)
    ]
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    log("All four provider clients are installed.")
    log("JARVIS provider configuration saved in " + str(config_path))


class SetupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS — Automatic setup")
        self.root.geometry("680x560")
        self.root.minsize(620, 500)
        self.root.configure(bg="#071321")
        self.events = queue.Queue()
        self.running = False
        self._build()
        self.root.after(100, self._pump)
        self.root.after(700, self.install)

    def _build(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TProgressbar", troughcolor="#14283a", background="#56bfff")
        tk.Label(self.root, text="J A R V I S", bg="#071321", fg="#a9e2ff",
                 font=("Segoe UI", 20, "bold")).pack(pady=(18, 2))
        tk.Label(self.root, text="Automatic runtime · AI provider installation · Account connection",
                 bg="#071321", fg="#88a9c1", font=("Segoe UI", 9)).pack(pady=(0, 14))
        self.progress = ttk.Progressbar(self.root, mode="indeterminate")
        self.progress.pack(fill="x", padx=22, pady=(0, 12))
        self.status_label = tk.Label(self.root, text="Preparing this PC…",
                 bg="#071321", fg="#d8edff", anchor="w")
        self.status_label.pack(fill="x", padx=22, pady=(0, 10))
        self.log = tk.Text(self.root, height=13, bg="#0b1c2b", fg="#bfe5ff",
                           insertbackground="white", relief="flat", wrap="word",
                           font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, padx=22, pady=(0, 12))
        buttons = tk.Frame(self.root, bg="#071321")
        buttons.pack(fill="x", padx=22, pady=(0, 18))
        self.install_btn = tk.Button(buttons, text="Retry installation", command=self.install,
            bg="#1675ad", fg="white", activebackground="#238bc8", relief="flat",
            padx=16, pady=10, font=("Segoe UI", 9, "bold"), state="disabled")
        self.install_btn.pack(side="left")
        self.connect_btn = tk.Button(buttons, text="Connect accounts", command=self.connect_all,
            bg="#15334a", fg="#ccecff", relief="flat", padx=16, pady=10, state="disabled")
        self.connect_btn.pack(side="left", padx=8)
        self.launch_btn = tk.Button(buttons, text="Launch JARVIS", command=self.launch,
            bg="#15334a", fg="#ccecff", relief="flat", padx=16, pady=10, state="disabled")
        self.launch_btn.pack(side="right")

    def log_line(self, message):
        self.events.put(("log", message))

    def install(self):
        if self.running:
            return
        self.running = True
        self.install_btn.config(state="disabled")
        self.connect_btn.config(state="disabled")
        self.progress.start(12)
        self.status_label.config(text="Installing the runtime and all four AI clients…")
        threading.Thread(target=self._install_worker, daemon=True).start()

    def _install_worker(self):
        try:
            install_providers(self.log_line)
            self.events.put(("installed", None))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def connect_all(self):
        if self.running:
            return
        self.running = True
        self.connect_btn.config(state="disabled")
        self.status_label.config(text="Opening official account sign-in flows…")
        threading.Thread(target=self._connect_worker, daemon=True).start()

    def _connect_worker(self):
        failures = []
        env = build_environment()
        for display, key, command, login in PROVIDERS:
            executable = command_path(command)
            if not executable:
                failures.append(display + ": command not found")
                self.log_line(display + " is not installed.")
                continue
            args = [executable] + (["login"] if key in ("copilot_cli", "codex_cli") else [])
            try:
                command_line = subprocess.list2cmdline(args)
                subprocess.Popen(
                    [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/k", command_line],
                    cwd=str(USER_DIR), env=env, creationflags=subprocess.CREATE_NEW_CONSOLE
                )
                self.log_line(display + " sign-in opened. Complete the vendor's browser/account approval.")
            except Exception as exc:
                failures.append(display + ": " + str(exc))
                self.log_line(display + " could not be started: " + str(exc))
        self.events.put(("connected", failures))

    def launch(self):
        exe = Path(sys.executable).resolve().parent / "orb_gui.exe"
        if not exe.exists():
            exe = Path(__file__).resolve().parent / "orb_gui.py"
        if exe.suffix == ".py":
            subprocess.Popen([sys.executable, str(exe)])
        else:
            subprocess.Popen([str(exe)])
        self.root.destroy()

    def _pump(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self.log.insert("end", str(payload) + "\n")
                    self.log.see("end")
                elif kind == "installed":
                    self.running = False
                    self.progress.stop()
                    self.status_label.config(text="All provider software installed. Connecting accounts…")
                    self.install_btn.config(state="disabled")
                    self.connect_btn.config(state="normal")
                    self.launch_btn.config(state="normal")
                    self.log.insert("end", "\nInstallation complete. Starting sign-in windows…\n")
                    self.root.after(1000, self.connect_all)
                elif kind == "connected":
                    self.running = False
                    self.status_label.config(text="Sign-in windows opened. Approve each account, then launch JARVIS.")
                    self.launch_btn.config(state="normal")
                    if payload:
                        self.log.insert("end", "\nSome sign-in windows need attention: " + "; ".join(payload) + "\n")
                elif kind == "error":
                    self.running = False
                    self.progress.stop()
                    self.install_btn.config(state="normal")
                    self.status_label.config(text="Setup could not complete automatically.")
                    messagebox.showerror("JARVIS setup", str(payload))
        except queue.Empty:
            pass
        self.root.after(100, self._pump)


def main():
    root = tk.Tk()
    SetupApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
