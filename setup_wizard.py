"""Automatic first-run Windows setup for JARVIS."""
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
    ("Google Gemini", "gemini_cli", "gemini", "@google/gemini-cli",
     ["--output-format", "text", "-p"], []),
    ("GitHub Copilot", "copilot_cli", "copilot", "@github/copilot",
     ["-p"], ["login"]),
    ("OpenAI Codex", "codex_cli", "codex", "@openai/codex",
     ["exec", "--ephemeral", "--sandbox", "read-only", "--color", "never"], ["login"]),
    ("Anthropic Claude", "claude_cli", "claude", "@anthropic-ai/claude-code",
     ["--output-format", "text", "--permission-mode", "plan", "-p"], []),
]


def install_private_node(log):
    USER_DIR.mkdir(parents=True, exist_ok=True)
    npm_cli = NODE_HOME / "node_modules" / "npm" / "bin" / "npm-cli.js"
    if (NODE_HOME / "node.exe").exists() and npm_cli.exists():
        log("Private Node.js runtime is already installed.")
        return
    log("Checking the official Node.js 22 release catalogue…")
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
    filename = f"node-{version}-win-x64.zip"
    base_url = f"https://nodejs.org/dist/{version}/"
    with urllib.request.urlopen(base_url + "SHASUMS256.txt", timeout=30) as response:
        manifest = response.read().decode("utf-8")
    expected = next((line.split()[0] for line in manifest.splitlines()
                     if line.split()[-1:] == [filename]), None)
    if not expected:
        raise RuntimeError("The official Node.js SHA-256 manifest did not list " + filename)
    archive_path = Path(tempfile.gettempdir()) / filename
    log("Downloading official Node.js " + version + " (Windows x64)…")
    digest = hashlib.sha256()
    with urllib.request.urlopen(base_url + filename, timeout=60) as response, open(archive_path, "wb") as output:
        while True:
            block = response.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
            output.write(block)
    if digest.hexdigest().lower() != expected.lower():
        archive_path.unlink(missing_ok=True)
        raise RuntimeError("Node.js archive checksum verification failed; download was discarded.")
    log("Checksum verified. Extracting the private runtime…")
    extract_dir = RUNTIME_DIR / "extract"
    if extract_dir.exists():
        shutil.rmtree(extract_dir)
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        archive.extractall(extract_dir)
    archive_path.unlink(missing_ok=True)
    extracted = next(extract_dir.glob("node-*-win-x64"), None)
    if not extracted:
        raise RuntimeError("The verified Node.js archive had an unexpected folder layout.")
    if NODE_HOME.exists():
        shutil.rmtree(NODE_HOME)
    extracted.rename(NODE_HOME)
    shutil.rmtree(extract_dir, ignore_errors=True)
    log("Private Node.js runtime installed. No administrator access was needed.")


def build_environment():
    env = os.environ.copy()
    env["PATH"] = os.pathsep.join([str(NPM_BIN), str(NODE_HOME), env.get("PATH", "")])
    env["NPM_CONFIG_PREFIX"] = str(NPM_BIN)
    env["npm_config_ignore_scripts"] = "false"
    return env


def package_entrypoint(package, binary):
    package_dir = NPM_BIN / "node_modules" / Path(package)
    manifest_path = package_dir / "package.json"
    if not manifest_path.exists():
        return None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    bins = manifest.get("bin", {})
    script = bins if isinstance(bins, str) else bins.get(binary)
    if not script and isinstance(bins, dict) and bins:
        script = next(iter(bins.values()))
    if not script:
        return None
    entry = (package_dir / script).resolve()
    if not entry.exists():
        return None
    node = NODE_HOME / "node.exe"
    if not node.exists():
        return None
    return [str(node), str(entry)]


def launch_terminal(args, env):
    # Open the vendor's interactive login flow in PowerShell, never through cmd.exe.
    def quote(value):
        return "'" + str(value).replace("'", "''") + "'"
    command = "& " + " ".join(quote(part) for part in args)
    command = "$env:PATH = " + quote(env.get("PATH", "")) + "; " + command
    powershell = os.path.join(
        os.environ.get("WINDIR", r"C:\\Windows"), "System32", "WindowsPowerShell",
        "v1.0", "powershell.exe"
    )
    return subprocess.Popen(
        [powershell, "-NoLogo", "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", command],
        cwd=str(USER_DIR), env=env, creationflags=subprocess.CREATE_NEW_CONSOLE
    )


def install_providers(log):
    USER_DIR.mkdir(parents=True, exist_ok=True)
    NPM_BIN.mkdir(parents=True, exist_ok=True)
    install_private_node(log)
    node = NODE_HOME / "node.exe"
    npm_cli = NODE_HOME / "node_modules" / "npm" / "bin" / "npm-cli.js"
    if not node.exists() or not npm_cli.exists():
        raise RuntimeError("The private Node.js/npm runtime is incomplete.")
    env = build_environment()
    for _, _, binary, package, _, _ in PROVIDERS:
        if package_entrypoint(package, binary):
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
        if not package_entrypoint(package, binary):
            raise RuntimeError(package + " installed but its CLI entrypoint could not be resolved.")
    config_path = USER_DIR / "config.json"
    config = {}
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            config = {}
    config["providers"] = []
    for index, (_, key, binary, package, args, _) in enumerate(PROVIDERS):
        entry = package_entrypoint(package, binary)
        if not entry:
            raise RuntimeError("Could not resolve the installed command for " + binary)
        config["providers"].append({
            "name": key, "auth_type": "cli", "enabled": True,
            "priority": index + 1, "command": entry + args
        })
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    log("All four AI clients installed and configured.")
    log("Configuration saved to " + str(config_path))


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
        self.retry_btn = tk.Button(buttons, text="Retry installation", command=self.install,
            bg="#1675ad", fg="white", activebackground="#238bc8", relief="flat",
            padx=16, pady=10, font=("Segoe UI", 9, "bold"), state="disabled")
        self.retry_btn.pack(side="left")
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
        self.retry_btn.config(state="disabled")
        self.connect_btn.config(state="disabled")
        self.progress.start(12)
        self.status_label.config(text="Installing the private runtime and all four AI clients…")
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
        self.status_label.config(text="Opening official account sign-in windows…")
        threading.Thread(target=self._connect_worker, daemon=True).start()

    def _connect_worker(self):
        failures = []
        env = build_environment()
        for display, _, binary, package, _, login_args in PROVIDERS:
            entry = package_entrypoint(package, binary)
            if not entry:
                failures.append(display + ": installed CLI entrypoint not found")
                self.log_line(display + " is not installed. Retry installation.")
                continue
            try:
                launch_terminal(entry + login_args, env)
                self.log_line(display + " sign-in opened. Complete its browser/account approval.")
            except Exception as exc:
                failures.append(display + ": " + str(exc))
                self.log_line(display + " sign-in could not be started: " + str(exc))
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
                    self.status_label.config(text="Provider software installed. Connecting accounts…")
                    self.retry_btn.config(state="disabled")
                    self.connect_btn.config(state="normal")
                    self.launch_btn.config(state="normal")
                    self.log.insert("end", "\nInstallation complete. Opening sign-in windows…\n")
                    self.root.after(1000, self.connect_all)
                elif kind == "connected":
                    self.running = False
                    self.status_label.config(text="Sign-in windows opened. Approve each account, then launch JARVIS.")
                    self.launch_btn.config(state="normal")
                    if payload:
                        self.log.insert("end", "\nSome sign-in windows need attention: " +
                                        "; ".join(payload) + "\n")
                elif kind == "error":
                    self.running = False
                    self.progress.stop()
                    self.retry_btn.config(state="normal")
                    self.status_label.config(text="Setup needs attention.")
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
