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
    ("Google Gemini", "gemini_cli", "gemini", "@google/gemini-cli",
     ["--output-format", "text", "-p"], []),
    ("GitHub Copilot", "copilot_cli", "copilot", "@github/copilot",
     ["-p"], ["login"]),
    ("OpenAI Codex", "codex_cli", "codex", "@openai/codex",
     ["exec", "--ephemeral", "--sandbox", "read-only", "--color", "never"], ["login"]),
    ("Anthropic Claude", "claude_cli", "claude", "@anthropic-ai/claude-code",
     ["--output-format", "text", "--permission-mode", "plan", "-p"], []),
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
    return [str(node), str(entry)]


def launch_terminal(args, env):
    command_line = subprocess.list2cmdline(args)
    return subprocess.Popen(
        [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/k", command_line],
        cwd=str(USER_DIR), env=env, creationflags=subprocess.CREATE_NEW_CONSOLE
    )

