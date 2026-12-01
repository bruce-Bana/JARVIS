"""Complete native JARVIS desktop application. Tkinter + standard library only."""
import math
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from pathlib import Path

import jarvis_multi

BG = "#071321"
PANEL = "#0b1c2c"
PANEL2 = "#10283b"
LINE = "#1b3b54"
TEXT = "#e4f4ff"
MUTED = "#88a9c1"
BLUE = "#65c8ff"
ACCENT = "#258ac4"
GREEN = "#69d7b0"
FONT = "Segoe UI"


class JarvisApp:
    def __init__(self, root):
        self.root = root
        self.runtime = jarvis_multi.create_runtime()
        self.events = queue.Queue()
        self.busy = False
        self.page = "Chat"
        self.nav = {}
        self.page_frame = None
        self.animation_phase = 0.0
        self.root.title("JARVIS")
        self.root.geometry("1180x760")
        self.root.minsize(900, 600)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._style()
        self._build_shell()
        self.show_page("Chat")
        self.root.after(80, self._pump)
        self.root.after(40, self._animate_orb)

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                        foreground=TEXT, rowheight=32, borderwidth=0,
                        font=(FONT, 10))
        style.configure("Treeview.Heading", background=PANEL2, foreground=MUTED,
                        relief="flat", font=(FONT, 9, "bold"))
        style.map("Treeview", background=[("selected", "#17466a")],
                  foreground=[("selected", TEXT)])
        style.configure("TProgressbar", troughcolor=PANEL2, background=BLUE)

    def _label(self, parent, value, size=10, color=TEXT, weight="normal", **kw):
        return tk.Label(parent, text=value, bg=kw.pop("bg", PANEL), fg=color,
                        font=(FONT, size, weight), **kw)

    def _button(self, parent, value, command, primary=False, **kw):
        return tk.Button(parent, text=value, command=command,
            bg=ACCENT if primary else PANEL2, fg=TEXT,
            activebackground="#319bd4" if primary else "#1b3e58",
            activeforeground="white", relief="flat", bd=0, cursor="hand2",
            font=(FONT, 9, "bold" if primary else "normal"),
            padx=14, pady=9, **kw)

    def _build_shell(self):
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(shell, bg="#081827", width=218)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        brand = tk.Frame(self.sidebar, bg="#081827")
        brand.pack(fill="x", padx=20, pady=(23, 24))
        self._label(brand, "J A R V I S", 17, "#b9e8ff", "bold", bg="#081827").pack(anchor="w")
        self._label(brand, "PERSONAL INTELLIGENCE", 7, MUTED, bg="#081827").pack(anchor="w", pady=(4, 0))
        self._label(self.sidebar, "WORKSPACE", 8, "#587c98", "bold", bg="#081827").pack(anchor="w", padx=20, pady=(0, 9))
        for name, glyph in (("Chat", "◉"), ("Memory", "◇"), ("Tasks", "▤"),
                            ("Providers", "⌘"), ("Settings", "⚙")):
            btn = tk.Button(self.sidebar, text=f"  {glyph}    {name}", anchor="w",
                command=lambda n=name: self.show_page(n), bg="#081827", fg=MUTED,
                activebackground="#102a40", activeforeground=TEXT, relief="flat",
                bd=0, padx=15, pady=12, font=(FONT, 10), cursor="hand2")
            btn.pack(fill="x", padx=10, pady=2)
            self.nav[name] = btn
        spacer = tk.Frame(self.sidebar, bg="#081827")
        spacer.pack(fill="both", expand=True)
        status = tk.Frame(self.sidebar, bg="#0b2031", highlightbackground=LINE, highlightthickness=1)
        status.pack(fill="x", padx=12, pady=14)
        self._label(status, "SYSTEM STATUS", 8, MUTED, "bold", bg="#0b2031").pack(anchor="w", padx=12, pady=(11, 4))
        self.status_dot = self._label(status, "●  READY", 9, GREEN, "bold", bg="#0b2031")
        self.status_dot.pack(anchor="w", padx=12, pady=(0, 10))
        self._label(self.sidebar, "JARVIS DESKTOP  ·  1.2", 8, "#54718a", bg="#081827").pack(anchor="w", padx=18, pady=(0, 16))

        self.main = tk.Frame(shell, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)
        self.topbar = tk.Frame(self.main, bg=BG, height=72)
        self.topbar.pack(fill="x", padx=28, pady=(15, 5))
        self.topbar.pack_propagate(False)
        self.page_title = self._label(self.topbar, "Chat", 18, TEXT, "bold", bg=BG)
        self.page_title.pack(side="left", anchor="center")
        self.top_hint = self._label(self.topbar, "Your personal AI workspace", 9, MUTED, bg=BG)
        self.top_hint.pack(side="left", padx=15, anchor="center")
        self.provider_badge = self._label(self.topbar, "●  CONNECTING", 8, BLUE, "bold", bg=BG)
        self.provider_badge.pack(side="right", anchor="center")
        self.content = tk.Frame(self.main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=26, pady=(4, 24))

    def _card(self, parent, padding=16):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        inner = tk.Frame(frame, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=padding, pady=padding)
        return frame, inner

    def show_page(self, name):
        self.page = name
        for key, btn in self.nav.items():
            btn.configure(bg="#12314a" if key == name else "#081827",
                          fg=TEXT if key == name else MUTED)
        self.page_title.configure(text=name)
        self.top_hint.configure(text={
            "Chat": "Talk, think and get things done",
            "Memory": "Your private, local knowledge store",
            "Tasks": "Keep track of what needs doing",
            "Providers": "AI connections and availability",
            "Settings": "Application preferences and data",
        }.get(name, "JARVIS desktop workspace"))
        for child in self.content.winfo_children():
            child.destroy()
        self.page_frame = tk.Frame(self.content, bg=BG)
        self.page_frame.pack(fill="both", expand=True)
        getattr(self, "_page_" + name.lower())()

    def _page_chat(self):
        head = tk.Frame(self.page_frame, bg=BG)
        head.pack(fill="x", pady=(0, 13))
        self._label(head, "Good to see you.", 15, TEXT, "bold", bg=BG).pack(anchor="w")
        self._label(head, "I'm ready. What would you like to work on?", 9, MUTED, bg=BG).pack(anchor="w", pady=(3, 0))
        card, inner = self._card(self.page_frame, 12)
        card.pack(fill="both", expand=True)
        self.chat_log = tk.Text(inner, bg=PANEL, fg=TEXT, insertbackground=TEXT,
            relief="flat", wrap="word", font=(FONT, 10), padx=10, pady=8,
            spacing1=5, spacing3=9, state="disabled", borderwidth=0)
        self.chat_log.pack(fill="both", expand=True)
        self.chat_log.tag_configure("you", foreground=BLUE, font=(FONT, 9, "bold"))
        self.chat_log.tag_configure("jarvis", foreground=GREEN, font=(FONT, 9, "bold"))
        self.chat_log.tag_configure("body", foreground=TEXT, lmargin1=10, lmargin2=10)
        self.chat_log.tag_configure("muted", foreground=MUTED, font=(FONT, 9))
        self._load_chat_history()
        composer = tk.Frame(inner, bg=PANEL2, highlightbackground=LINE, highlightthickness=1)
        composer.pack(fill="x", pady=(10, 0))
        self.chat_entry = tk.Text(composer, height=3, bg=PANEL2, fg=TEXT,
            insertbackground=TEXT, relief="flat", wrap="word", font=(FONT, 10),
            padx=12, pady=10, undo=True)
        self.chat_entry.pack(side="left", fill="both", expand=True)
        self.chat_entry.bind("<Control-Return>", self._send_chat)
        self._button(composer, "Send  ➤", self._send_chat, True).pack(side="right", padx=9, pady=9)
        self._label(inner, "Enter a message  ·  Ctrl + Enter to send  ·  Your conversations are stored locally",
                    8, MUTED, bg=PANEL).pack(anchor="w", pady=(8, 0))

    def _load_chat_history(self):
        rows = self.runtime.store.query(
            "SELECT role,content FROM messages ORDER BY id ASC LIMIT 100", fetch=True)
        self.chat_log.configure(state="normal")
        for role, content in rows:
            self._append_message("you" if role == "user" else "jarvis", content, persist=False)
        self.chat_log.configure(state="disabled")
        self.chat_log.see("end")

    def _append_message(self, role, content, persist=False):
        self.chat_log.configure(state="normal")
        label = "YOU" if role == "you" else "JARVIS"
        self.chat_log.insert("end", label + "\n", role)
        self.chat_log.insert("end", str(content).strip() + "\n\n", "body")
        self.chat_log.configure(state="disabled")
        self.chat_log.see("end")

    def _send_chat(self, event=None):
        if self.busy:
            return "break"
        prompt = self.chat_entry.get("1.0", "end").strip()
        if not prompt:
            return "break"
        self.chat_entry.delete("1.0", "end")
        self._append_message("you", prompt)
        self.busy = True
        self.status_dot.configure(text="●  THINKING", fg=BLUE)
        self._append_message("jarvis", "Thinking…")
        def worker():
            try:
                answer = self.runtime.brain.ask(prompt)
            except Exception as exc:
                answer = "I ran into a problem: " + str(exc)
            self.events.put(("answer", answer))
        threading.Thread(target=worker, daemon=True).start()
        return "break"

    def _page_memory(self):
        top = tk.Frame(self.page_frame, bg=BG)
        top.pack(fill="x", pady=(0, 14))
        self._label(top, "Long-term memory", 14, TEXT, "bold", bg=BG).pack(anchor="w")
        self._label(top, "Notes you save stay on this device in your JARVIS database.", 9, MUTED, bg=BG).pack(anchor="w", pady=(3, 0))
        card, inner = self._card(self.page_frame)
        card.pack(fill="both", expand=True)
        actions = tk.Frame(inner, bg=PANEL)
        actions.pack(fill="x", pady=(0, 12))
        self._button(actions, "+  Add memory", self._add_memory, True).pack(side="left")
        self._button(actions, "Delete selected", self._delete_memory).pack(side="left", padx=8)
        self.memory_tree = ttk.Treeview(inner, columns=("id", "note", "date"), show="headings")
        self.memory_tree.heading("id", text="ID")
        self.memory_tree.heading("note", text="MEMORY")
        self.memory_tree.heading("date", text="SAVED")
        self.memory_tree.column("id", width=55, stretch=False)
        self.memory_tree.column("note", width=550)
        self.memory_tree.column("date", width=145, stretch=False)
        self.memory_tree.pack(fill="both", expand=True)
        self._refresh_memories()

    def _refresh_memories(self):
        if not hasattr(self, "memory_tree") or not self.memory_tree.winfo_exists(): return
        for item in self.memory_tree.get_children(): self.memory_tree.delete(item)
        rows = self.runtime.store.query("SELECT id,content,at FROM memories ORDER BY id DESC", fetch=True)
        for mid, note, stamp in rows:
            self.memory_tree.insert("", "end", iid=str(mid), values=(mid, note, time.strftime("%d %b %Y", time.localtime(stamp))))

    def _add_memory(self):
        note = simpledialog.askstring("Add memory", "What should JARVIS remember?", parent=self.root)
        if note and note.strip():
            try:
                self.runtime.store.query("INSERT INTO memories(content,at) VALUES(?,?)", (note.strip()[:1000], time.time()))
            except Exception as exc:
                messagebox.showerror("Memory", str(exc))
            self._refresh_memories()

    def _delete_memory(self):
        selected = self.memory_tree.selection()
        if not selected: return
        if not messagebox.askyesno("Delete memory", "Delete the selected memory item?"): return
        for item in selected:
            self.runtime.store.query("DELETE FROM memories WHERE id=?", (int(item),))
        self._refresh_memories()

    def _page_tasks(self):
        self._label(self.page_frame, "Your task list", 14, TEXT, "bold", bg=BG).pack(anchor="w")
        self._label(self.page_frame, "A simple local checklist for things you want to get done.", 9, MUTED, bg=BG).pack(anchor="w", pady=(3, 14))
        card, inner = self._card(self.page_frame)
        card.pack(fill="both", expand=True)
        actions = tk.Frame(inner, bg=PANEL)
        actions.pack(fill="x", pady=(0, 12))
        self._button(actions, "+  New task", self._add_task, True).pack(side="left")
        self._button(actions, "Mark complete", self._complete_task).pack(side="left", padx=8)
        self._button(actions, "Delete", self._delete_task).pack(side="left")
        self.task_tree = ttk.Treeview(inner, columns=("id", "state", "task"), show="headings")
        for col, title in (("id", "ID"), ("state", "STATUS"), ("task", "TASK")):
            self.task_tree.heading(col, text=title)
        self.task_tree.column("id", width=55, stretch=False)
        self.task_tree.column("state", width=110, stretch=False)
        self.task_tree.column("task", width=600)
        self.task_tree.pack(fill="both", expand=True)
        self._refresh_tasks()

    def _refresh_tasks(self):
        if not hasattr(self, "task_tree") or not self.task_tree.winfo_exists(): return
        for item in self.task_tree.get_children(): self.task_tree.delete(item)
        rows = self.runtime.store.query("SELECT id,title,done FROM tasks ORDER BY done ASC,id DESC", fetch=True)
        for tid, title, done in rows:
            self.task_tree.insert("", "end", iid=str(tid), values=(tid, "Complete" if done else "Open", title))

    def _add_task(self):
        title = simpledialog.askstring("New task", "What needs to be done?", parent=self.root)
        if title and title.strip():
            self.runtime.store.query("INSERT INTO tasks(title,done,at) VALUES(?,0,?)", (title.strip()[:300], time.time()))
            self._refresh_tasks()

    def _complete_task(self):
        selected = self.task_tree.selection()
        for item in selected:
            self.runtime.store.query("UPDATE tasks SET done=1-done WHERE id=?", (int(item),))
        self._refresh_tasks()

    def _delete_task(self):
        selected = self.task_tree.selection()
        if not selected: return
        for item in selected:
            self.runtime.store.query("DELETE FROM tasks WHERE id=?", (int(item),))
        self._refresh_tasks()

    def _page_providers(self):
        self._label(self.page_frame, "AI provider connections", 14, TEXT, "bold", bg=BG).pack(anchor="w")
        self._label(self.page_frame, "JARVIS uses connected providers in priority order and falls back when one is unavailable.", 9, MUTED, bg=BG).pack(anchor="w", pady=(3, 14))
        pool = getattr(self.runtime.brain, "pool", None)
        providers = getattr(pool, "providers", []) if pool else []
        card, inner = self._card(self.page_frame)
        card.pack(fill="x")
        if providers:
            for provider in providers:
                row = tk.Frame(inner, bg=PANEL2)
                row.pack(fill="x", pady=4)
                self._label(row, "●", 10, GREEN, "bold", bg=PANEL2).pack(side="left", padx=12, pady=10)
                self._label(row, provider.name, 10, TEXT, "bold", bg=PANEL2).pack(side="left", pady=10)
                self._label(row, getattr(provider, "model", "Connected"), 8, MUTED, bg=PANEL2).pack(side="right", padx=12, pady=10)
        else:
            self._label(inner, "No provider is currently connected.", 10, TEXT, bg=PANEL).pack(anchor="w", pady=7)
        self._label(self.page_frame, "Connect more providers", 12, TEXT, "bold", bg=BG).pack(anchor="w", pady=(18, 8))
        details, body = self._card(self.page_frame)
        details.pack(fill="x")
        self._label(body, "API-key providers are configured in the private file %APPDATA%\\JARVIS\\.env. Add a key there, then restart JARVIS. Official Gemini, Copilot, Codex and Claude sign-in is handled by the first-run setup wizard. Provider credentials are never shown in this screen.", 9, MUTED, bg=PANEL, justify="left", wraplength=760).pack(anchor="w")
        self._button(body, "Open private credentials file", self._open_env).pack(anchor="w", pady=(12, 0))

    def _open_env(self):
        path = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))) / "JARVIS" / ".env"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            example = Path(__file__).resolve().parent / ".env.example"
            if example.exists(): path.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
            else: path.write_text("# Add provider API keys here\n", encoding="utf-8")
        try: os.startfile(str(path))
        except Exception as exc: messagebox.showerror("Open credentials", str(exc))

    def _page_settings(self):
        self._label(self.page_frame, "Application settings", 14, TEXT, "bold", bg=BG).pack(anchor="w")
        self._label(self.page_frame, "Manage local data and application information.", 9, MUTED, bg=BG).pack(anchor="w", pady=(3, 14))
        card, inner = self._card(self.page_frame)
        card.pack(fill="x")
        data_path = self.runtime.c.get("data_dir", "")
        for title, value in (("Application", "JARVIS Native Desktop"), ("Interface", "Tkinter · Native Windows window"),
                             ("Storage", "SQLite · Local device"), ("Data folder", data_path),
                             ("Python runtime", os.sys.version.split()[0])):
            row = tk.Frame(inner, bg=PANEL)
            row.pack(fill="x", pady=6)
            self._label(row, title, 9, MUTED, bg=PANEL).pack(side="left")
            self._label(row, value, 9, TEXT, bg=PANEL).pack(side="right")
        self._button(inner, "Open data folder", self._open_data_folder).pack(anchor="w", pady=(12, 0))
        about, about_inner = self._card(self.page_frame)
        about.pack(fill="x", pady=(14, 0))
        self._label(about_inner, "Built for focused work", 11, TEXT, "bold", bg=PANEL).pack(anchor="w")
        self._label(about_inner, "JARVIS runs as a native desktop application. It does not use HTML, a browser dashboard, Electron, a webview, or batch launchers. Conversations, memories and tasks are stored locally.", 9, MUTED, bg=PANEL, justify="left", wraplength=760).pack(anchor="w", pady=(6, 0))

    def _open_data_folder(self):
        path = Path(self.runtime.c.get("data_dir", str(Path.home() / ".jarvis")))
        path.mkdir(parents=True, exist_ok=True)
        try: os.startfile(str(path))
        except Exception as exc: messagebox.showerror("Open folder", str(exc))

    def _animate_orb(self):
        self.animation_phase += 0.06
        # Small animated signal at the top-right; native canvas, not a webview.
        if hasattr(self, "provider_badge") and self.provider_badge.winfo_exists():
            pool = getattr(self.runtime.brain, "pool", None)
            count = len(getattr(pool, "providers", [])) if pool else 0
            self.provider_badge.configure(text=f"●  {count} PROVIDER{'S' if count != 1 else ''}",
                                          fg=GREEN if count else MUTED)
        self.root.after(1400, self._animate_orb)

    def _pump(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "answer":
                    self.busy = False
                    self.status_dot.configure(text="●  READY", fg=GREEN)
                    if self.page == "Chat" and hasattr(self, "chat_log") and self.chat_log.winfo_exists():
                        self.chat_log.configure(state="normal")
                        # Replace the temporary Thinking line with the actual response.
                        content = self.chat_log.get("1.0", "end")
                        marker = "JARVIS\nThinking…\n\n"
                        pos = content.rfind(marker)
                        if pos >= 0:
                            start = f"1.0+{pos}c"
                            end = f"1.0+{pos+len(marker)}c"
                            self.chat_log.delete(start, end)
                        self.chat_log.configure(state="disabled")
                        self._append_message("jarvis", payload)
                    elif self.page == "Memory":
                        self._refresh_memories()
                    elif self.page == "Tasks":
                        self._refresh_tasks()
        except queue.Empty:
            pass
        self.root.after(90, self._pump)

    def close(self):
        try: self.runtime.store.close()
        finally: self.root.destroy()


def main():
    root = tk.Tk()
    JarvisApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
