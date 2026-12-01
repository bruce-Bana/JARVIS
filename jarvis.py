"""JARVIS local-first assistant server. Standard library only."""
import argparse
import json
import os
import secrets
import sqlite3
import threading
import time
import urllib.request
import urllib.error
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DEFAULT = {"name": "JARVIS", "model": "qwen2.5:3b",
           "ollama_url": "http://127.0.0.1:11434", "port": 8765,
           "data_dir": "~/.jarvis"}


def config():
    c = dict(DEFAULT)
    appdata_root = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
    appdata = appdata_root / "JARVIS" / "config.json"
    p = appdata if appdata.exists() else ROOT / "config.json"
    if p.exists():
        try:
            c.update(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    c["data_dir"] = str(Path(c["data_dir"]).expanduser())
    Path(c["data_dir"]).mkdir(parents=True, exist_ok=True)
    return c


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.RLock()
        with self.db:
            self.db.executescript(
                "CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,role TEXT,content TEXT,at REAL);"
                "CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY,content TEXT UNIQUE,at REAL);"
                "CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,title TEXT,done INTEGER DEFAULT 0,at REAL);"
            )

    def query(self, sql, args=(), fetch=False):
        with self.lock, self.db:
            cur = self.db.execute(sql, args)
            return cur.fetchall() if fetch else cur.lastrowid

    def close(self):
        self.db.close()


class Brain:
    def __init__(self, c, s):
        self.c, self.s = c, s

    def ask(self, prompt):
        text = prompt.strip()
        low = text.lower()
        if low in ("help", "/help"):
            return ("Try: time, status, remember <note>, memories, forget <id>, "
                    "or ask a question when an AI provider is connected.")
        if low in ("time", "what time is it"):
            return time.strftime("It is %A, %d %B %Y at %H:%M:%S.")
        if low in ("status", "system status"):
            return "JARVIS is online. Model: " + self.c["model"] + "."
        if low.startswith("remember "):
            note = text[9:].strip()
            if note:
                try:
                    self.s.query("INSERT INTO memories(content,at) VALUES(?,?)",
                                 (note[:1000], time.time()))
                except sqlite3.IntegrityError:
                    pass
                return "Saved to local memory."
            return "Tell me what to remember."
        if low in ("memories", "show memories"):
            rows = self.s.query("SELECT id,content FROM memories ORDER BY id DESC LIMIT 50",
                                fetch=True)
            return "\n".join(str(i) + ". " + v for i, v in rows) if rows else "Your memory is empty."
        if low.startswith("forget "):
            try:
                self.s.query("DELETE FROM memories WHERE id=?", (int(text.split()[1]),))
                return "Memory entry removed."
            except (ValueError, IndexError):
                return "Use forget <number>."
        self.s.query("INSERT INTO messages(role,content,at) VALUES(?,?,?)",
                     ("user", text, time.time()))
        hist = self.s.query("SELECT role,content FROM messages ORDER BY id DESC LIMIT 16",
                            fetch=True)[::-1]
        payload = {"model": self.c["model"], "stream": False,
                   "messages": [{"role": "system", "content":
                                 "You are JARVIS, a capable concise personal desktop assistant. "
                                 "Be honest about actions. You cannot control the computer unless "
                                 "a permitted tool is implemented."}] +
                               [{"role": r, "content": v} for r, v in hist]}
        req = urllib.request.Request(
            self.c["ollama_url"].rstrip("/") + "/api/chat",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=90) as res:
                answer = json.loads(res.read()).get("message", {}).get("content", "") or \
                         "The model returned an empty answer."
        except (OSError, ValueError) as exc:
            answer = "Ollama is unavailable. Start it and pull " + self.c["model"] + \
                     ". Details: " + str(exc)
        self.s.query("INSERT INTO messages(role,content,at) VALUES(?,?,?)",
                     ("assistant", answer, time.time()))
        return answer


class Runtime:
    def __init__(self, c):
        self.c = c
        self.store = Store(str(Path(c["data_dir"]) / "jarvis.sqlite3"))
        self.brain = Brain(c, self.store)
        self.token = secrets.token_urlsafe(24)
        self.started = time.time()
        self.busy = False

    def state(self):
        tasks = self.store.query("SELECT id,title,done FROM tasks ORDER BY id DESC LIMIT 30",
                                 fetch=True)
        mem = self.store.query("SELECT COUNT(*) FROM memories", fetch=True)[0][0]
        msgs = self.store.query("SELECT role,content FROM messages ORDER BY id DESC LIMIT 20",
                                fetch=True)[::-1]
        return {"name": self.c["name"], "model": self.c.get("active_model", self.c["model"]),
                "provider": self.c.get("active_provider", "ollama"), "busy": self.busy,
                "uptime": int(time.time() - self.started), "memory_count": mem,
                "tasks": [{"id": i, "title": t, "done": bool(d)} for i, t, d in tasks],
                "messages": [{"role": r, "content": v} for r, v in msgs]}


class Handler(BaseHTTPRequestHandler):
    runtime = None

    def log_message(self, *args):
        pass

    def json(self, status, data):
        raw = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def auth(self):
        return secrets.compare_digest(self.headers.get("X-Jarvis-Token", ""),
                                      self.runtime.token)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            raw = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
            raw = raw.replace("__TOKEN__", self.runtime.token).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if path in ("/app.js", "/style.css"):
            name = path[1:]
            raw = (ROOT / "web" / name).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript" if name.endswith(".js") else "text/css")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if not self.auth():
            return self.json(401, {"error": "unauthorised"})
        if path == "/api/state":
            return self.json(200, self.runtime.state())
        if path == "/api/health":
            return self.json(200, {"ok": True})
        return self.json(404, {"error": "not found"})

    def do_POST(self):
        if not self.auth():
            return self.json(401, {"error": "unauthorised"})
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
        except ValueError:
            return self.json(400, {"error": "invalid JSON"})
        path = urlparse(self.path).path
        s = self.runtime.store
        if path == "/api/chat":
            prompt = str(data.get("text", "")).strip()
            if not prompt:
                return self.json(400, {"error": "empty message"})
            if self.runtime.busy:
                return self.json(409, {"error": "JARVIS is busy"})
            self.runtime.busy = True

            def work():
                try:
                    self.runtime.brain.ask(prompt)
                finally:
                    self.runtime.busy = False

            threading.Thread(target=work, daemon=True).start()
            return self.json(202, {"accepted": True})
        if path == "/api/memory":
            note = str(data.get("content", "")).strip()
            if not note:
                return self.json(400, {"error": "empty memory"})
            try:
                s.query("INSERT INTO memories(content,at) VALUES(?,?)", (note[:1000], time.time()))
            except sqlite3.IntegrityError:
                pass
            return self.json(200, {"ok": True})
        if path == "/api/tasks":
            title = str(data.get("title", "")).strip()
            if not title:
                return self.json(400, {"error": "empty task"})
            s.query("INSERT INTO tasks(title,at) VALUES(?,?)", (title[:240], time.time()))
            return self.json(200, {"ok": True})
        if path == "/api/tasks/toggle":
            try:
                s.query("UPDATE tasks SET done=1-done WHERE id=?", (int(data["id"]),))
            except (KeyError, ValueError):
                return self.json(400, {"error": "invalid task id"})
            return self.json(200, {"ok": True})
        return self.json(404, {"error": "not found"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--doctor", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--cli", action="store_true")
    args = parser.parse_args()
    c = config()
    if args.doctor:
        import sys
        print("JARVIS diagnostic")
        print("Python", sys.version.split()[0])
        print("Data", c["data_dir"])
        try:
            with urllib.request.urlopen(c["ollama_url"].rstrip("/") + "/api/tags", timeout=2) as response:
                print("Ollama online:", json.loads(response.read()).get("models", []))
        except OSError:
            print("Ollama offline (optional)")
        return
    rt = Runtime(c)
    if args.cli:
        print("JARVIS CLI · type help or exit")
        try:
            while True:
                prompt = input("You > ").strip()
                if prompt.lower() in ("exit", "quit"):
                    break
                if prompt:
                    print("JARVIS > " + rt.brain.ask(prompt))
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye.")
        finally:
            rt.store.close()
        return
    cls = type("JARVISHandler", (Handler,), {"runtime": rt})
    http = ThreadingHTTPServer(("127.0.0.1", int(c["port"])), cls)
    url = "http://127.0.0.1:" + str(c["port"]) + "/"
    print("JARVIS online:", url, "| Ctrl+C to stop")
    if not args.no_browser:
        threading.Timer(.6, lambda: webbrowser.open(url)).start()
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        print("Stopping JARVIS…")
    finally:
        http.server_close()
        rt.store.close()


if __name__ == "__main__":
    main()
