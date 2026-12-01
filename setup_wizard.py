"""First-run Windows setup: install official AI CLIs and open their sign-in flows."""
import json
import os
import queue
import shutil
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

APPDATA = Path(os.environ.get("APPDATA", str(Path.home() / "AppData/Roaming")))
USER_DIR = APPDATA / "JARVIS"
NPM_BIN = APPDATA / "npm"

PROVIDERS = [
    ("Google Gemini", "gemini_cli", "gemini", ["gemini"], "gemini"),
    ("GitHub Copilot", "copilot_cli", "copilot", ["copilot"], "copilot login"),
    ("OpenAI Codex", "codex_cli", "codex", ["codex"], "codex login"),
    ("Anthropic Claude", "claude_cli", "claude", ["claude"], "claude"),
]


def run_command(args, timeout=1800):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, check=False,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def command_path(name):
    found = shutil.which(name)
    if found:
        return found
    for suffix in (".cmd", ".exe", ".bat"):
        candidate = NPM_BIN / (name + suffix)
        if candidate.exists():
            return str(candidate)
    return None


def run_installer_command(args, log):
    log("Running: " + " ".join(args))
    result = run_command(args)
    if result.stdout:
        log(result.stdout[-3000:])
    if result.stderr:
        log(result.stderr[-3000:])
    if result.returncode:
        raise RuntimeError("Command failed (" + str(result.returncode) + "): " + " ".join(args))
    return result


def ensure_winget(log):
    if shutil.which("winget"):
        return
    raise RuntimeError(
        "Windows Package Manager (winget) is missing. Install or update 'App Installer' "
        "from Microsoft Store, then run JARVIS Setup again."
    )


def refresh_path():
    extra = [r"C:\Program Files\nodejs", str(NPM_BIN)]
    current = os.environ.get("PATH", "")
    os.environ["PATH"] = os.pathsep.join(extra + [current])


def ensure_node(log):
    refresh_path()
    npm_candidate = Path(r"C:\Program Files\nodejs\npm.cmd")
    if shutil.which("node") and (shutil.which("npm") or npm_candidate.exists()):
        log("Node.js and npm are already installed.")
        return
    ensure_winget(log)
    run_installer_command([
        "winget", "install", "--id", "OpenJS.NodeJS.LTS", "-e", "--silent",
        "--accept-package-agreements", "--accept-source-agreements"
    ], log)
    refresh_path()
    if not shutil.which("node") and not Path(r"C:\Program Files\nodejs\node.exe").exists():
        raise RuntimeError("Node.js installation finished but node.exe was not found. Restart Windows and run setup again.")
    if not shutil.which("npm") and not Path(r"C:\Program Files\nodejs\npm.cmd").exists():
        raise RuntimeError("npm was not found after installing Node.js. Restart Windows and run setup again.")
    log("Node.js and npm are ready.")


def install_providers(log):
    USER_DIR.mkdir(parents=True, exist_ok=True)
    NPM_BIN.mkdir(parents=True, exist_ok=True)
    ensure_node(log)
    env = os.environ.copy()
    env["PATH"] = str(NPM_BIN) + os.pathsep + env.get("PATH", "")
    env["NPM_CONFIG_PREFIX"] = str(APPDATA / "npm")
    npm = shutil.which("npm") or str(Path(r"C:\Program Files\nodejs\npm.cmd"))
    if not Path(npm).exists() and not shutil.which("npm"):
        raise RuntimeError("npm could not be located after Node.js setup.")
    # Install npm packages into the user's profile rather than requiring admin rights.
    for package, binary in (("@google/gemini-cli", "gemini"), ("@openai/codex", "codex")):
        if command_path(binary):
            log(binary + " is already installed.")
            continue
        log("Installing " + package + " for the current Windows user…")
        npm_command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c",
                       '"' + npm + '" install -g ' + package]
        result = subprocess.run(npm_command, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=1800, env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.stdout:
            log(result.stdout[-2500:])
        if result.stderr:
            log(result.stderr[-2500:])
        if result.returncode:
            raise RuntimeError("Could not install " + package + ". " + (result.stderr or result.stdout)[-1200:])
    ensure_winget(log)
    for package_id, binary in (("GitHub.Copilot", "copilot"), ("Anthropic.ClaudeCode", "claude")):
        if command_path(binary):
            log(binary + " is already installed.")
            continue
        log("Installing " + package_id + "…")
        run_installer_command([
            "winget", "install", "--id", package_id, "-e", "--silent",
            "--accept-package-agreements", "--accept-source-agreements"
        ], log)
    config_path = USER_DIR / "config.json"
    config = {}
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            config = {}
    config["providers"] = [
        {"name": key, "auth_type": "cli", "enabled": True, "priority": i + 1}
        for i, (_, key, _, _, _) in enumerate(PROVIDERS)
    ]
    USER_DIR.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    log("Provider configuration saved to " + str(config_path))
    log("Installation stage completed. Sign in to each provider from the next screen.")


class SetupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS — First-run setup")
        self.root.geometry("680x560")
        self.root.minsize(620, 500)
        self.root.configure(bg="#071321")
        self.events = queue.Queue()
        self.running = False
        self.status = {}
        self._build()
        self.root.after(100, self._pump)
        self.root.after(700, self.install)

    def _build(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TProgressbar", troughcolor="#14283a", background="#56bfff")
        tk.Label(self.root, text="J A R V I S", bg="#071321", fg="#a9e2ff",
                 font=("Segoe UI", 20, "bold")).pack(pady=(18, 2))
        tk.Label(self.root, text="Automatic installation · Provider setup · Account sign-in",
                 bg="#071321", fg="#88a9c1", font=("Segoe UI", 9)).pack(pady=(0, 14))
        self.progress = ttk.Progressbar(self.root, mode="indeterminate")
        self.progress.pack(fill="x", padx=22, pady=(0, 12))
        self.status_label = tk.Label(self.root, text="Ready to prepare this PC.",
                 bg="#071321", fg="#d8edff", anchor="w")
        self.status_label.pack(fill="x", padx=22, pady=(0, 10))
        self.log = tk.Text(self.root, height=13, bg="#0b1c2b", fg="#bfe5ff",
                           insertbackground="white", relief="flat", wrap="word",
                           font=("Consolas", 9))
        self.log.pack(fill="both", expand=True, padx=22, pady=(0, 12))
        self.buttons = tk.Frame(self.root, bg="#071321")
        self.buttons.pack(fill="x", padx=22, pady=(0, 18))
        self.install_btn = tk.Button(self.buttons, text="Install everything",
            command=self.install, bg="#1675ad", fg="white", activebackground="#238bc8",
            relief="flat", padx=16, pady=10, font=("Segoe UI", 9, "bold"))
        self.install_btn.pack(side="left")
        self.connect_btn = tk.Button(self.buttons, text="Connect accounts",
            command=self.connect_all, bg="#15334a", fg="#ccecff", relief="flat",
            padx=16, pady=10, state="disabled")
        self.connect_btn.pack(side="left", padx=8)
        self.launch_btn = tk.Button(self.buttons, text="Launch JARVIS",
            command=self.launch, bg="#15334a", fg="#ccecff", relief="flat",
            padx=16, pady=10, state="disabled")
        self.launch_btn.pack(side="right")

    def log_line(self, text):
        self.events.put(("log", text))

    def install(self):
        if self.running:
            return
        self.running = True
        self.install_btn.config(state="disabled")
        self.progress.start(12)
        self.status_label.config(text="Installing Node.js and the four official AI clients…")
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
        self.status_label.config(text="Opening provider sign-in terminals…")
        threading.Thread(target=self._connect_worker, daemon=True).start()

    def _connect_worker(self):
        failures = []
        for display, key, command, _, login in PROVIDERS:
            executable = command_path(command)
            if not executable:
                failures.append(display + ": command not found")
                self.log_line(display + " is not installed. Run Install everything first.")
                continue
            self.log_line("Starting " + display + " sign-in: " + login)
            try:
                if key == "gemini_cli":
                    args = [executable]
                elif key == "copilot_cli":
                    args = [executable, "login"]
                elif key == "codex_cli":
                    args = [executable, "login"]
                else:
                    args = [executable]
                command_line = subprocess.list2cmdline(args)
                subprocess.Popen([os.environ.get("COMSPEC", "cmd.exe"), "/d", "/k", command_line],
                    cwd=str(USER_DIR), creationflags=subprocess.CREATE_NEW_CONSOLE)
                self.log_line("Complete the browser/account steps in the " + display + " window, then close it.")
            except Exception as exc:
                failures.append(display + ": " + str(exc))
                self.log_line(display + " sign-in could not be started: " + str(exc))
        self.events.put(("connected", failures))

    def launch(self):
        exe = Path(sys_executable_dir()) / "orb_gui.exe"
        if not exe.exists():
            exe = Path(__file__).resolve().parent / "orb_gui.py"
        if exe.suffix == ".py":
            import sys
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
                    self.status_label.config(text="Provider software installed. Next, connect your accounts.")
                    self.connect_btn.config(state="normal")
                    self.launch_btn.config(state="normal")
                    self.log.insert("end", "\nInstallation complete. Opening provider sign-in windows…\n")
                    self.root.after(1200, self.connect_all)
                elif kind == "connected":
                    self.running = False
                    self.status_label.config(text="Sign-in windows opened. Finish any approvals, then launch JARVIS.")
                    self.launch_btn.config(state="normal")
                    if payload:
                        self.log.insert("end", "\nSome sign-in windows could not be opened: " + "; ".join(payload) + "\n")
                elif kind == "error":
                    self.running = False
                    self.progress.stop()
                    self.install_btn.config(state="normal")
                    self.status_label.config(text="Setup needs attention.")
                    messagebox.showerror("JARVIS setup", str(payload))
        except queue.Empty:
            pass
        self.root.after(100, self._pump)


def sys_executable_dir():
    import sys
    return str(Path(sys.executable).resolve().parent)


def main():
    root = tk.Tk()
    SetupApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
