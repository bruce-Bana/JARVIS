"""Smart, non-destructive native setup and repair for JARVIS on Windows."""
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
import urllib.request
import zipfile
from pathlib import Path
from tkinter import messagebox, ttk

USER_DIR = Path(os.environ.get("APPDATA", str(Path.home() / "AppData/Roaming"))) / "JARVIS"
RUNTIME_DIR = USER_DIR / "runtime"
NODE_HOME = RUNTIME_DIR / "node"
NPM_BIN = USER_DIR / "npm"
MIN_NODE_MAJOR = 22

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


def _node_major(node_path):
    try:
        result = subprocess.run(
            [str(node_path), "--version"], capture_output=True, text=True,
            timeout=8, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        version = (result.stdout or "").strip().lstrip("v")
        return int(version.split(".", 1)[0]) if result.returncode == 0 else 0
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return 0


def _npm_cli_for(node_path):
    node_dir = Path(node_path).resolve().parent
    candidates = [
        node_dir / "node_modules" / "npm" / "bin" / "npm-cli.js",
        node_dir.parent / "lib" / "node_modules" / "npm" / "bin" / "npm-cli.js",
    ]
    npm_command = shutil.which("npm")
    if npm_command:
        npm_dir = Path(npm_command).resolve().parent
        candidates.append(npm_dir / "node_modules" / "npm" / "bin" / "npm-cli.js")
    return next((path for path in candidates if path.is_file()), None)


def find_node_runtime():
    """Prefer a valid JARVIS-private Node runtime, then reuse system Node 22+."""
    private_node = NODE_HOME / "node.exe"
    if private_node.is_file() and _node_major(private_node) >= MIN_NODE_MAJOR:
        npm_cli = _npm_cli_for(private_node)
        if npm_cli:
            return str(private_node), str(npm_cli), "JARVIS private runtime"

    system_node = shutil.which("node.exe") or shutil.which("node")
    if system_node and _node_major(system_node) >= MIN_NODE_MAJOR:
        npm_cli = _npm_cli_for(system_node)
        if npm_cli:
            return str(Path(system_node).resolve()), str(npm_cli), "Existing system Node.js"
    return None


def install_private_node(log):
    """Install the official Node 22 runtime only when no suitable runtime exists."""
    existing = find_node_runtime()
    if existing:
        log("Reusing " + existing[2] + "; no Node.js download is needed.")
        return existing

    USER_DIR.mkdir(parents=True, exist_ok=True)
    log("No compatible Node.js 22+ runtime found. Downloading the official Node.js 22 release…")
    request = urllib.request.Request(
        "https://nodejs.org/dist/index.json",
        headers={"User-Agent": "JARVIS-Setup/1.3"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        releases = json.loads(response.read().decode("utf-8"))
    release = next(
        (item for item in releases
         if item.get("version", "").startswith("v22.") and item.get("lts")), None
    )
    if not release:
        release = next(
            (item for item in releases if item.get("version", "").startswith("v22.")), None
        )
    if not release:
        raise RuntimeError("Could not find an official supported Node.js 22 release.")

    version = release["version"]
    filename = f"node-{version}-win-x64.zip"
    base_url = f"https://nodejs.org/dist/{version}/"
    with urllib.request.urlopen(base_url + "SHASUMS256.txt", timeout=30) as response:
        manifest = response.read().decode("utf-8")
    expected = next(
        (line.split()[0] for line in manifest.splitlines()
         if line.split()[-1:] == [filename]), None
    )
    if not expected:
        raise RuntimeError("The official Node.js checksum manifest did not list " + filename)

    archive_path = Path(tempfile.gettempdir()) / filename
    digest = hashlib.sha256()
    log("Downloading " + filename + "…")
    with urllib.request.urlopen(base_url + filename, timeout=90) as response, open(archive_path, "wb") as output:
        while True:
            block = response.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
            output.write(block)
    if digest.hexdigest().lower() != expected.lower():
        archive_path.unlink(missing_ok=True)
        raise RuntimeError("Node.js SHA-256 verification failed. The archive was discarded.")

    log("Checksum verified. Installing Node.js into the JARVIS user folder…")
    extract_dir = RUNTIME_DIR / "extract"
    if extract_dir.exists():
        shutil.rmtree(extract_dir)
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        archive.extractall(extract_dir)
    archive_path.unlink(missing_ok=True)

    extracted = next(extract_dir.glob("node-*-win-x64"), None)
    if not extracted:
        raise RuntimeError("The verified Node.js archive has an unexpected folder layout.")
    if NODE_HOME.exists():
        shutil.rmtree(NODE_HOME)
    extracted.rename(NODE_HOME)
    shutil.rmtree(extract_dir, ignore_errors=True)

    result = find_node_runtime()
    if not result:
        raise RuntimeError("Node.js was extracted but its runtime could not be verified.")
    log("Private Node.js runtime is ready.")
    return result


def build_environment(node_path=None):
    env = os.environ.copy()
    paths = [str(NPM_BIN)]
    if node_path:
        paths.append(str(Path(node_path).resolve().parent))
    if NODE_HOME.exists():
        paths.append(str(NODE_HOME))
    paths.append(env.get("PATH", ""))
    env["PATH"] = os.pathsep.join(item for item in paths if item)
    env["NPM_CONFIG_PREFIX"] = str(NPM_BIN)
    env["npm_config_fund"] = "false"
    env["npm_config_audit"] = "false"
    env["npm_config_update_notifier"] = "false"
    return env


def node_modules_roots(node_path=None, npm_cli=None):
    """Find both JARVIS-managed and existing system-wide npm package locations."""
    roots = [NPM_BIN / "node_modules"]
    runtime = find_node_runtime() if not node_path else None
    node = node_path or (runtime[0] if runtime else None)
    npm = npm_cli or (runtime[1] if runtime else None)
    if node and npm:
        try:
            result = subprocess.run(
                [node, npm, "root", "-g"], capture_output=True, text=True,
                timeout=12, check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            global_root = Path((result.stdout or "").strip())
            if result.returncode == 0 and global_root.is_dir():
                roots.append(global_root)
        except (OSError, subprocess.TimeoutExpired):
            pass
    # npm's standard Windows global prefix is also commonly on PATH.
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry:
            candidate = Path(entry) / "node_modules"
            if candidate.is_dir():
                roots.append(candidate)
    unique = []
    seen = set()
    for root in roots:
        key = str(root.resolve()).casefold()
        if key not in seen:
            seen.add(key)
            unique.append(root)
    return unique


def package_entrypoint(package, binary, node_path=None, search_roots=None):
    """Return a verified [node.exe, package-entry.js] pair from any npm prefix."""
    runtime = find_node_runtime() if not node_path else None
    node = node_path or (runtime[0] if runtime else None)
    if not node or not Path(node).is_file():
        return None
    roots = search_roots if search_roots is not None else node_modules_roots(node)
    for root in roots:
        package_dir = Path(root) / Path(package)
        manifest_path = package_dir / "package.json"
        if not manifest_path.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        bins = manifest.get("bin", {})
        script = bins if isinstance(bins, str) else bins.get(binary)
        if not script and isinstance(bins, dict) and bins:
            script = next(iter(bins.values()))
        if not script:
            continue
        entry = (package_dir / script).resolve()
        if entry.is_relative_to(package_dir.resolve()) and entry.is_file():
            return [str(Path(node).resolve()), str(entry)]
    return None


def read_user_config():
    path = USER_DIR / "config.json"
    if not path.exists():
        return {}, path
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Configuration root must be an object.")
        return value, path
    except (OSError, ValueError) as exc:
        raise RuntimeError(
            "Your existing JARVIS config could not be read. It has not been overwritten: "
            + str(exc)
        ) from exc


def merge_provider_config(node_path, log, npm_cli=None):
    """Add/update only JARVIS-managed CLI entries; preserve all other user settings."""
    config, config_path = read_user_config()
    providers = config.setdefault("providers", [])
    if not isinstance(providers, list):
        raise RuntimeError("The providers setting in config.json must be a list.")

    roots = node_modules_roots(node_path, npm_cli)
    for index, (_, key, binary, package, args, _) in enumerate(PROVIDERS):
        entry = package_entrypoint(package, binary, node_path, roots)
        if not entry:
            raise RuntimeError("Installed CLI entrypoint not found: " + package)
        existing = next(
            (item for item in providers
             if isinstance(item, dict) and item.get("name") == key), None
        )
        if existing is None:
            providers.append({
                "name": key, "auth_type": "cli", "enabled": True,
                "priority": index + 1, "command": entry + args
            })
            log("Added provider configuration: " + key)
        else:
            existing["auth_type"] = "cli"
            existing["command"] = entry + args
            existing.setdefault("enabled", True)
            existing.setdefault("priority", index + 1)
            log("Verified provider configuration: " + key)

    USER_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = config_path.with_suffix(".json.tmp")
    temp_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    temp_path.replace(config_path)
    log("Existing settings and custom providers were preserved.")


def detect_components():
    """Read-only detection. No downloads, installs, login prompts or config writes."""
    runtime = find_node_runtime()
    rows = []
    if runtime:
        rows.append(("Node.js 22+ runtime", "Installed", runtime[2]))
        node_path = runtime[0]
    else:
        rows.append(("Node.js 22+ runtime", "Missing", "Will use private JARVIS runtime"))
        node_path = None

    roots = node_modules_roots(node_path, runtime[1]) if runtime else []
    for display, _, binary, package, _, _ in PROVIDERS:
        installed = package_entrypoint(package, binary, node_path, roots) if node_path else None
        rows.append((
            display + " CLI",
            "Installed" if installed else "Missing",
            package if installed else "Will install only this missing package"
        ))

    try:
        config, config_path = read_user_config()
        configured = config.get("providers", [])
        keys = {item.get("name") for item in configured if isinstance(item, dict)}
        missing = [key for _, key, _, _, _, _ in PROVIDERS if key not in keys]
        rows.append((
            "Provider configuration",
            "Ready" if not missing else "Needs update",
            "Existing settings are preserved" if not missing else "Missing: " + ", ".join(missing)
        ))
    except RuntimeError as exc:
        rows.append(("Provider configuration", "Needs attention", str(exc)))
    return rows


def install_missing(log):
    """Install only missing runtime/CLIs, then safely merge managed provider settings."""
    runtime = find_node_runtime()
    if runtime:
        log("Detected " + runtime[2] + " (" + runtime[0] + "). Reusing it.")
    else:
        runtime = install_private_node(log)

    node_path, npm_cli, source = runtime
    NPM_BIN.mkdir(parents=True, exist_ok=True)
    env = build_environment(node_path)

    roots = node_modules_roots(node_path, npm_cli)
    for display, _, binary, package, _, _ in PROVIDERS:
        if package_entrypoint(package, binary, node_path, roots):
            log(display + " is already installed. Skipping.")
            continue

        log("Installing missing component: " + display + "…")
        result = subprocess.run(
            [node_path, npm_cli, "install", "--global", "--prefix", str(NPM_BIN),
             "--no-audit", "--no-fund", package],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=1800, env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        if result.stdout:
            log(result.stdout[-1800:])
        if result.stderr:
            log(result.stderr[-1800:])
        if result.returncode:
            raise RuntimeError(
                "Could not install " + package + ". "
                + (result.stderr or result.stdout or "npm returned an error")[-1200:]
            )
        if not package_entrypoint(package, binary, node_path, roots):
            raise RuntimeError(package + " installed, but its CLI entrypoint did not verify.")
        log(display + " installed and verified.")

    merge_provider_config(node_path, log, npm_cli)
    log("Setup check complete. Existing installations were reused.")


def launch_login_windows(log):
    """Open official vendor sign-in only after the user explicitly requests it."""
    runtime = find_node_runtime()
    if not runtime:
        raise RuntimeError("Node.js is not installed. Run Install missing components first.")
    node_path = runtime[0]
    env = build_environment(node_path)
    opened = 0
    roots = node_modules_roots(node_path, runtime[1])
    for display, _, binary, package, _, login_args in PROVIDERS:
        entry = package_entrypoint(package, binary, node_path, roots)
        if not entry:
            log(display + " is not installed. Run Install missing components first.")
            continue
        subprocess.Popen(
            entry + login_args, cwd=str(USER_DIR), env=env,
            creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        )
        log(display + " sign-in window opened. Approve it with the provider.")
        opened += 1
    if not opened:
        raise RuntimeError("No installed provider sign-in clients were found.")


class SetupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS Setup & Repair")
        self.root.geometry("760x650")
        self.root.minsize(680, 570)
        self.root.configure(bg="#edf4fa")
        self.events = queue.Queue()
        self.running = False
        self.rows = []
        self._style()
        self._build()
        self.root.after(100, self._pump)
        self.root.after(250, self.refresh_detection)

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview", background="#ffffff", fieldbackground="#ffffff",
            foreground="#172b3d", rowheight=34, borderwidth=0,
            font=("Segoe UI", 9)
        )
        style.configure(
            "Treeview.Heading", background="#f4f8fc", foreground="#71869a",
            relief="flat", font=("Segoe UI", 8, "bold"), padding=(9, 8)
        )
        style.map(
            "Treeview", background=[("selected", "#e5f3fd")],
            foreground=[("selected", "#172b3d")]
        )
        style.configure(
            "TProgressbar", troughcolor="#dcebf6", background="#3c9edb",
            bordercolor="#dcebf6"
        )

    def _label(self, parent, value, size=9, color="#172b3d", weight="normal", **kw):
        return tk.Label(
            parent, text=value, bg=kw.pop("bg", "#ffffff"), fg=color,
            font=("Segoe UI", size, weight), **kw
        )

    def _button(self, parent, value, command, primary=False):
        return tk.Button(
            parent, text=value, command=command,
            bg="#3c9edb" if primary else "#f3f8fc",
            fg="#ffffff" if primary else "#233c50",
            activebackground="#247db8" if primary else "#e5f3fd",
            activeforeground="#ffffff" if primary else "#172b3d",
            relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI", 9, "bold" if primary else "normal"),
            padx=15, pady=9, highlightthickness=0
        )

    def _build(self):
        header = tk.Frame(self.root, bg="#ffffff", highlightbackground="#dce7f1", highlightthickness=1)
        header.pack(fill="x")
        brand = tk.Frame(header, bg="#ffffff")
        brand.pack(fill="x", padx=23, pady=(18, 16))
        mark = tk.Canvas(brand, width=38, height=38, bg="#ffffff", highlightthickness=0)
        mark.pack(side="left", padx=(0, 12))
        mark.create_oval(3, 3, 35, 35, outline="#3c9edb", width=2)
        mark.create_oval(11, 11, 27, 27, fill="#e5f3fd", outline="#3c9edb")
        mark.create_oval(17, 17, 21, 21, fill="#3c9edb", outline="#3c9edb")
        words = tk.Frame(brand, bg="#ffffff")
        words.pack(side="left")
        self._label(words, "JARVIS", 16, "#172b3d", "bold").pack(anchor="w")
        self._label(words, "SETUP  /  REPAIR", 7, "#71869a", "bold").pack(anchor="w", pady=(1, 0))
        self.status_pill = self._label(
            brand, "CHECKING SYSTEM", 8, "#247db8", "bold", bg="#e5f3fd",
            padx=10, pady=6
        )
        self.status_pill.pack(side="right", anchor="center")

        body = tk.Frame(self.root, bg="#edf4fa")
        body.pack(fill="both", expand=True, padx=22, pady=18)
        self._label(body, "Your PC, checked first.", 16, "#172b3d", "bold", bg="#edf4fa").pack(anchor="w")
        self._label(
            body,
            "JARVIS checks what is already installed and adds only what is missing. "
            "Your sign-ins, API keys, settings and local data are left untouched.",
            9, "#71869a", bg="#edf4fa", justify="left", wraplength=680
        ).pack(anchor="w", pady=(4, 14))

        card = tk.Frame(body, bg="#ffffff", highlightbackground="#dce7f1", highlightthickness=1)
        card.pack(fill="both", expand=True)
        inner = tk.Frame(card, bg="#ffffff")
        inner.pack(fill="both", expand=True, padx=13, pady=13)
        self._label(inner, "COMPONENT CHECK", 8, "#71869a", "bold").pack(anchor="w", pady=(1, 8))
        self.tree = ttk.Treeview(
            inner, columns=("status", "detail"), show="tree headings",
            selectmode="browse", height=7
        )
        self.tree.heading("#0", text="COMPONENT", anchor="w")
        self.tree.heading("status", text="STATUS", anchor="w")
        self.tree.heading("detail", text="DETAIL", anchor="w")
        self.tree.column("#0", width=190, stretch=False)
        self.tree.column("status", width=105, stretch=False)
        self.tree.column("detail", width=350, stretch=True)
        self.tree.pack(fill="both", expand=True)

        self.progress = ttk.Progressbar(inner, mode="indeterminate")
        self.progress.pack(fill="x", pady=(13, 8))
        self.activity = tk.Text(
            inner, height=6, bg="#f6f9fc", fg="#50677b",
            relief="flat", wrap="word", font=("Consolas", 8),
            padx=9, pady=7, state="disabled", borderwidth=0
        )
        self.activity.pack(fill="x")

        footer = tk.Frame(body, bg="#edf4fa")
        footer.pack(fill="x", pady=(13, 0))
        self.install_btn = self._button(footer, "Install missing components", self.install, True)
        self.install_btn.pack(side="left")
        self.connect_btn = self._button(footer, "Connect accounts", self.connect)
        self.connect_btn.pack(side="left", padx=(8, 0))
        self.launch_btn = self._button(footer, "Launch JARVIS", self.launch)
        self.launch_btn.pack(side="right")

        self._label(
            body, "No administrator access required  ·  No reinstall of working components",
            7, "#8b9eae", bg="#edf4fa"
        ).pack(anchor="center", pady=(11, 0))

    def _log(self, message):
        self.events.put(("log", message))

    def refresh_detection(self):
        try:
            self.rows = detect_components()
            for item in self.tree.get_children():
                self.tree.delete(item)
            for name, status, detail in self.rows:
                self.tree.insert("", "end", text=name, values=(status, detail))
            missing = sum(status == "Missing" for _, status, _ in self.rows)
            needs = any(status in ("Needs update", "Needs attention") for _, status, _ in self.rows)
            if missing or needs:
                self.status_pill.configure(text="ACTION NEEDED", fg="#9a641d", bg="#fff3dd")
            else:
                self.status_pill.configure(text="ALL COMPONENTS READY", fg="#237e62", bg="#e5f6ef")
            self._log(
                "System scan complete: "
                + ("some components need installation or repair." if missing or needs
                   else "all required components are present.")
            )
        except Exception as exc:
            self.status_pill.configure(text="CHECK FAILED", fg="#b84f5b", bg="#fdecef")
            self._log("Detection error: " + str(exc))

    def _set_running(self, running, status):
        self.running = running
        self.install_btn.configure(state="disabled" if running else "normal")
        self.connect_btn.configure(state="disabled" if running else "normal")
        self.launch_btn.configure(state="disabled" if running else "normal")
        if running:
            self.progress.start(12)
        else:
            self.progress.stop()
        self.status_pill.configure(text=status)

    def install(self):
        if self.running:
            return
        self._set_running(True, "CHECKING / INSTALLING")
        self._log("Starting a fresh component check. Already-installed components will be skipped.")
        threading.Thread(target=self._install_worker, daemon=True).start()

    def _install_worker(self):
        try:
            install_missing(self._log)
            self.events.put(("install_done", None))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def connect(self):
        if self.running:
            return
        self._set_running(True, "OPENING SIGN-IN")
        self._log("Account sign-in was requested. No credentials are read or replaced by JARVIS.")
        threading.Thread(target=self._connect_worker, daemon=True).start()

    def _connect_worker(self):
        try:
            launch_login_windows(self._log)
            self.events.put(("connect_done", None))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def launch(self):
        exe = Path(sys.executable).resolve().parent / "JARVIS.exe"
        if not exe.is_file():
            exe = Path(__file__).resolve().parent / "orb_gui.py"
        try:
            if exe.suffix.lower() == ".py":
                subprocess.Popen([sys.executable, str(exe)])
            else:
                subprocess.Popen([str(exe)])
            self.root.destroy()
        except OSError as exc:
            messagebox.showerror("Launch JARVIS", str(exc), parent=self.root)

    def _append_log(self, message):
        self.activity.configure(state="normal")
        stamp = time.strftime("%H:%M:%S")
        self.activity.insert("end", f"{stamp}  {message}\n")
        self.activity.see("end")
        self.activity.configure(state="disabled")

    def _pump(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self._append_log(payload)
                elif kind == "install_done":
                    self._set_running(False, "SETUP COMPLETE")
                    self._append_log("All available components have been checked and configured.")
                    self.refresh_detection()
                    self.launch_btn.configure(state="normal")
                elif kind == "connect_done":
                    self._set_running(False, "SIGN-IN WINDOWS OPENED")
                    self._append_log("Finish sign-in in each provider's own window.")
                    self.launch_btn.configure(state="normal")
                elif kind == "error":
                    self._set_running(False, "ACTION NEEDED")
                    self._append_log("Setup stopped: " + str(payload))
                    messagebox.showerror("JARVIS setup", str(payload), parent=self.root)
                    self.refresh_detection()
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self.root.after(100, self._pump)


def main():
    root = tk.Tk()
    SetupApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
