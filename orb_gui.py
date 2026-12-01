"""JARVIS native Windows desktop application.

A compact, responsive Tkinter interface. No browser, HTML, webview, or batch launcher.
"""
import math
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk, filedialog
from pathlib import Path

import jarvis_multi
from autonomy import AgentOrchestrator, WorkflowScheduler
from knowledge import KnowledgeBase
from skills import SkillRegistry
from permissions import PermissionGate, ComputerController
from integrations import TelegramBot, WhatsAppCloud

# Calm, high-contrast light-blue workspace palette.
BG = "#edf4fa"
SURFACE = "#ffffff"
SURFACE_ALT = "#f5f9fd"
SIDEBAR = "#f8fbff"
LINE = "#dce7f1"
TEXT = "#172b3d"
MUTED = "#71869a"
BLUE = "#3c9edb"
BLUE_DARK = "#247db8"
BLUE_PALE = "#e5f3fd"
GREEN = "#269b78"
RED = "#c85b65"
FONT = "Segoe UI"


class JarvisApp:
    def __init__(self, root):
        self.root = root
        self.runtime = jarvis_multi.create_runtime()
        self.orchestrator = AgentOrchestrator(self.runtime.brain.pool) if hasattr(self.runtime.brain, 'pool') else None
        self.knowledge = KnowledgeBase(self.runtime.store)
        self.skills = SkillRegistry(Path(os.environ.get('APPDATA', str(Path.home() / 'AppData' / 'Roaming'))) / 'JARVIS' / 'skills')
        self.scheduler = WorkflowScheduler(self.runtime.store, lambda name, prompt: threading.Thread(target=lambda: self.runtime.brain.ask('Scheduled workflow: ' + name + '\n' + prompt), daemon=True).start())
        self.scheduler.start()
        self.events = queue.Queue()
        self.busy = False
        self.page = "Chat"
        self.nav = {}
        self.animation_phase = 0.0
        self.chat_bubbles = []
        self.root.title("JARVIS")
        self.root.geometry("1240x800")
        self.root.minsize(940, 640)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._style()
        self._build_shell()
        self.show_page("Chat")
        self.root.after(80, self._pump)
        self.root.after(70, self._animate_orb)

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview", background=SURFACE, fieldbackground=SURFACE,
            foreground=TEXT, rowheight=36, borderwidth=0,
            font=(FONT, 9), relief="flat"
        )
        style.configure(
            "Treeview.Heading", background=SURFACE_ALT, foreground=MUTED,
            relief="flat", borderwidth=0, font=(FONT, 8, "bold"),
            padding=(10, 9)
        )
        style.map(
            "Treeview", background=[("selected", BLUE_PALE)],
            foreground=[("selected", TEXT)]
        )
        style.configure(
            "Vertical.TScrollbar", background=LINE, troughcolor=SURFACE,
            bordercolor=SURFACE, arrowcolor=MUTED
        )
        style.configure(
            "TProgressbar", troughcolor=BLUE_PALE, background=BLUE,
            bordercolor=BLUE_PALE, lightcolor=BLUE, darkcolor=BLUE
        )

    def _label(self, parent, value, size=10, color=TEXT, weight="normal", **kw):
        return tk.Label(
            parent, text=value, bg=kw.pop("bg", SURFACE), fg=color,
            font=(FONT, size, weight), **kw
        )

    def _button(self, parent, value, command, primary=False, compact=False, **kw):
        return tk.Button(
            parent, text=value, command=command,
            bg=BLUE if primary else SURFACE_ALT,
            fg="#ffffff" if primary else TEXT,
            activebackground=BLUE_DARK if primary else BLUE_PALE,
            activeforeground="#ffffff" if primary else TEXT,
            relief="flat", bd=0, cursor="hand2",
            font=(FONT, 9, "bold" if primary else "normal"),
            padx=12 if compact else 16, pady=7 if compact else 9,
            highlightthickness=0, **kw
        )

    def _card(self, parent, padding=16):
        frame = tk.Frame(
            parent, bg=SURFACE, highlightbackground=LINE,
            highlightthickness=1, bd=0
        )
        inner = tk.Frame(frame, bg=SURFACE)
        inner.pack(fill="both", expand=True, padx=padding, pady=padding)
        return frame, inner

    def _build_shell(self):
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(shell, bg=SIDEBAR, width=206)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=19, pady=(24, 26))
        mark = tk.Canvas(brand, width=34, height=34, bg=SIDEBAR,
                         highlightthickness=0)
        mark.pack(side="left", padx=(0, 10))
        mark.create_oval(3, 3, 31, 31, outline=BLUE, width=2)
        mark.create_oval(10, 10, 24, 24, fill=BLUE_PALE, outline=BLUE, width=1)
        mark.create_oval(15, 15, 19, 19, fill=BLUE, outline=BLUE)
        brand_text = tk.Frame(brand, bg=SIDEBAR)
        brand_text.pack(side="left")
        self._label(brand_text, "JARVIS", 15, TEXT, "bold", bg=SIDEBAR).pack(anchor="w")
        self._label(brand_text, "PERSONAL AI", 7, MUTED, "bold", bg=SIDEBAR).pack(anchor="w", pady=(1, 0))

        self._label(
            self.sidebar, "WORKSPACE", 8, "#91a3b4", "bold", bg=SIDEBAR
        ).pack(anchor="w", padx=19, pady=(0, 8))

        nav_items = (
            ("Chat", "◉"), ("Memory", "◇"), ("Tasks", "▤"),
            ("Providers", "⌘"), ("Knowledge", "▧"), ("Automation", "◷"), ("Skills", "✧"), ("Computer", "⌘"), ("Integrations", "⇄"), ("Settings", "⚙")
        )
        for name, glyph in nav_items:
            btn = tk.Button(
                self.sidebar, text=f"  {glyph}    {name}", anchor="w",
                command=lambda n=name: self.show_page(n),
                bg=SIDEBAR, fg=MUTED, activebackground=BLUE_PALE,
                activeforeground=BLUE_DARK, relief="flat", bd=0,
                padx=13, pady=10, font=(FONT, 9, "bold" if name == "Chat" else "normal"),
                cursor="hand2", highlightthickness=0
            )
            btn.pack(fill="x", padx=9, pady=2)
            self.nav[name] = btn

        spacer = tk.Frame(self.sidebar, bg=SIDEBAR)
        spacer.pack(fill="both", expand=True)

        status_card = tk.Frame(
            self.sidebar, bg=SURFACE, highlightbackground=LINE,
            highlightthickness=1
        )
        status_card.pack(fill="x", padx=12, pady=(10, 12))
        self._label(status_card, "ASSISTANT STATUS", 7, MUTED, "bold").pack(
            anchor="w", padx=11, pady=(10, 4)
        )
        self.status_dot = self._label(
            status_card, "●  READY", 9, GREEN, "bold"
        )
        self.status_dot.pack(anchor="w", padx=11, pady=(0, 10))
        self._label(
            self.sidebar, "DESKTOP EDITION  ·  1.4", 7, "#9aabba",
            bg=SIDEBAR
        ).pack(anchor="w", padx=17, pady=(0, 15))

        self.main = tk.Frame(shell, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)

        self.topbar = tk.Frame(
            self.main, bg=SURFACE, height=62,
            highlightbackground=LINE, highlightthickness=1
        )
        self.topbar.pack(fill="x")
        self.topbar.pack_propagate(False)
        top_inner = tk.Frame(self.topbar, bg=SURFACE)
        top_inner.pack(fill="both", expand=True, padx=25)
        self.page_title = self._label(
            top_inner, "Chat", 14, TEXT, "bold", bg=SURFACE
        )
        self.page_title.pack(side="left", anchor="center")
        self.top_hint = self._label(
            top_inner, "Your personal AI workspace", 9, MUTED, bg=SURFACE
        )
        self.top_hint.pack(side="left", padx=14, anchor="center")
        self.provider_badge = self._label(
            top_inner, "●  CHECKING", 8, BLUE_DARK, "bold", bg=SURFACE
        )
        self.provider_badge.pack(side="right", anchor="center")

        self.content = tk.Frame(self.main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=24, pady=20)

    def show_page(self, name):
        self.page = name
        for key, btn in self.nav.items():
            active = key == name
            btn.configure(
                bg=BLUE_PALE if active else SIDEBAR,
                fg=BLUE_DARK if active else MUTED,
                font=(FONT, 9, "bold" if active else "normal")
            )
        self.page_title.configure(text=name)
        self.top_hint.configure(text={
            "Chat": "Talk, plan and get things done",
            "Memory": "Your private knowledge store",
            "Tasks": "Your personal task list",
            "Providers": "AI connections and availability",
            "Knowledge": "Search your private document library",
            "Automation": "Schedule recurring assistant workflows",
            "Skills": "Manage reusable assistant skills",
            "Computer": "Permission-controlled browser actions",
            "Integrations": "Optional Telegram and WhatsApp connections",
            "Settings": "Application preferences and data",
        }.get(name, "JARVIS desktop workspace"))
        for child in self.content.winfo_children():
            child.destroy()
        self.page_frame = tk.Frame(self.content, bg=BG)
        self.page_frame.pack(fill="both", expand=True)
        getattr(self, "_page_" + name.lower())()

    def _orb(self, parent, size=76):
        canvas = tk.Canvas(
            parent, width=size, height=size, bg=SURFACE,
            highlightthickness=0
        )
        canvas.pack()
        canvas._orb_size = size
        canvas._orb_items = (
            canvas.create_oval(5, 5, size-5, size-5, outline="#c5e8fb", width=2),
            canvas.create_oval(12, 12, size-12, size-12, outline="#8bcdf2", width=2),
            canvas.create_oval(size*.34, size*.34, size*.66, size*.66,
                               fill=BLUE_PALE, outline=BLUE, width=2),
            canvas.create_oval(size*.46, size*.46, size*.54, size*.54,
                               fill=BLUE, outline=BLUE)
        )
        return canvas

    def _page_chat(self):
        hero = tk.Frame(self.page_frame, bg=BG)
        hero.pack(fill="x", pady=(0, 14))
        orb_wrap = tk.Frame(hero, bg=BG)
        orb_wrap.pack(side="left", padx=(0, 13))
        self.orb_canvas = self._orb(orb_wrap, 68)
        copy = tk.Frame(hero, bg=BG)
        copy.pack(side="left", fill="y", expand=True)
        self._label(copy, "Good to see you.", 16, TEXT, "bold", bg=BG).pack(
            anchor="w", pady=(7, 2)
        )
        self._label(
            copy, "I'm ready when you are. What would you like to work on?",
            9, MUTED, bg=BG
        ).pack(anchor="w")
        self._label(
            hero, "PRIVATE  ·  LOCAL MEMORY", 7, MUTED, "bold", bg=BG
        ).pack(side="right", anchor="center", padx=4)

        card, inner = self._card(self.page_frame, 12)
        card.pack(fill="both", expand=True)
        chat_area = tk.Frame(inner, bg=SURFACE)
        chat_area.pack(fill="both", expand=True)
        self.chat_canvas = tk.Canvas(
            chat_area, bg=SURFACE, highlightthickness=0, bd=0
        )
        scroll = ttk.Scrollbar(
            chat_area, orient="vertical", command=self.chat_canvas.yview
        )
        self.chat_canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.chat_canvas.pack(side="left", fill="both", expand=True)
        self.chat_inner = tk.Frame(self.chat_canvas, bg=SURFACE)
        self.chat_window = self.chat_canvas.create_window(
            (0, 0), window=self.chat_inner, anchor="nw"
        )
        self.chat_inner.bind(
            "<Configure>",
            lambda _e: self.chat_canvas.configure(
                scrollregion=self.chat_canvas.bbox("all")
            )
        )
        self.chat_canvas.bind(
            "<Configure>",
            lambda e: self.chat_canvas.itemconfigure(
                self.chat_window, width=e.width
            )
        )
        self._load_chat_history()

        composer = tk.Frame(
            inner, bg=SURFACE_ALT, highlightbackground=LINE,
            highlightthickness=1
        )
        composer.pack(fill="x", pady=(12, 0))
        self.chat_entry = tk.Text(
            composer, height=2, bg=SURFACE_ALT, fg=TEXT,
            insertbackground=TEXT, relief="flat", wrap="word",
            font=(FONT, 10), padx=12, pady=9, undo=True,
            borderwidth=0, highlightthickness=0
        )
        self.chat_entry.pack(side="left", fill="both", expand=True, padx=(3, 0), pady=3)
        self.chat_entry.insert("1.0", "")
        self.multi_agent_var = tk.BooleanVar(value=False)
        tk.Checkbutton(inner, text="Multi-agent mode", variable=self.multi_agent_var, bg=SURFACE, fg=MUTED, activebackground=SURFACE, selectcolor=BLUE_PALE, font=(FONT, 8)).pack(anchor="w", pady=(7, 0))
        self.active_skill = ""
        self._button(inner, "Choose a skill", self._select_chat_skill, compact=True).pack(anchor="w", pady=(4, 0))
        self.chat_entry.bind("<Control-Return>", self._send_chat)
        self._button(
            composer, "Send  ↗", self._send_chat, True, compact=True
        ).pack(side="right", padx=8, pady=7)
        self._label(
            inner, "Ctrl + Enter to send     ·     Conversations stay on this device",
            7, MUTED, bg=SURFACE
        ).pack(anchor="w", pady=(8, 0))

    def _load_chat_history(self):
        rows = self.runtime.store.query(
            "SELECT role,content FROM messages ORDER BY id ASC LIMIT 100",
            fetch=True
        )
        for role, content in rows:
            self._append_message(
                "you" if role == "user" else "jarvis", content, scroll=False
            )
        self.chat_canvas.after_idle(
            lambda: self.chat_canvas.yview_moveto(1.0)
        )

    def _append_message(self, role, content, scroll=True):
        if not hasattr(self, "chat_inner") or not self.chat_inner.winfo_exists():
            return
        outer = tk.Frame(self.chat_inner, bg=SURFACE)
        outer.pack(fill="x", pady=(3, 8), padx=(4, 4))
        is_user = role == "you"
        bubble_bg = BLUE_PALE if is_user else SURFACE_ALT
        bubble = tk.Frame(
            outer, bg=bubble_bg, highlightbackground=LINE,
            highlightthickness=1
        )
        bubble.pack(
            anchor="e" if is_user else "w",
            padx=(70, 0) if is_user else (0, 70)
        )
        label_row = tk.Frame(bubble, bg=bubble_bg)
        label_row.pack(fill="x", padx=11, pady=(8, 2))
        self._label(
            label_row, "YOU" if is_user else "JARVIS", 7,
            BLUE_DARK if is_user else GREEN, "bold", bg=bubble_bg
        ).pack(side="left")
        body = tk.Label(
            bubble, text=str(content).strip(), bg=bubble_bg, fg=TEXT,
            font=(FONT, 9), justify="left", anchor="w",
            wraplength=max(320, self.chat_canvas.winfo_width() - 210),
            padx=11, pady=(2, 10)
        )
        body.pack(anchor="w", fill="x")
        self.chat_bubbles.append(outer)
        if scroll:
            self.chat_canvas.after_idle(
                lambda: self.chat_canvas.yview_moveto(1.0)
            )

    def _select_chat_skill(self):
        names = [item["name"] for item in self.skills.list()]
        if not names:
            messagebox.showinfo("Skills", "Create a skill in the Skills workspace first.", parent=self.root); return
        choice = simpledialog.askstring("Choose skill", "Available skills:\n" + "\n".join(names), parent=self.root)
        if choice and choice in names:
            self.active_skill = choice
            messagebox.showinfo("Skills", "Active skill: " + choice, parent=self.root)

    def _send_chat(self, event=None):
        if self.busy:
            return "break"
        prompt = self.chat_entry.get("1.0", "end").strip()
        if not prompt:
            return "break"
        self.chat_entry.delete("1.0", "end")
        if self.active_skill:
            try:
                prompt = "Apply these skill instructions:\n" + self.skills.get_prompt(self.active_skill) + "\n\nUser request:\n" + prompt
            except KeyError:
                self.active_skill = ""
        self._append_message("you", prompt)
        self.busy = True
        self.status_dot.configure(text="●  THINKING", fg=BLUE)
        self.provider_badge.configure(text="●  WORKING", fg=BLUE_DARK)
        use_multi_agent = self.multi_agent_var.get()

        def worker():
            try:
                if use_multi_agent and self.orchestrator:
                    answer = self.orchestrator.run(prompt)["final"]
                else:
                    excerpts = self.knowledge.context(prompt)
                    request = ("Use these local document excerpts when relevant; do not invent facts.\n\n" + excerpts + "\n\nUser request: " + prompt) if excerpts else prompt
                    answer = self.runtime.brain.ask(request)
            except Exception as exc:
                answer = "I ran into a problem: " + str(exc)
            self.events.put(("answer", answer))

        threading.Thread(target=worker, daemon=True).start()
        return "break"

    def _page_memory(self):
        self._page_intro(
            "Long-term memory",
            "Save useful notes and let JARVIS refer to them in future conversations."
        )
        card, inner = self._card(self.page_frame, 14)
        card.pack(fill="both", expand=True)
        actions = tk.Frame(inner, bg=SURFACE)
        actions.pack(fill="x", pady=(0, 12))
        self._button(actions, "+  Add memory", self._add_memory, True, compact=True).pack(side="left")
        self._button(actions, "Delete selected", self._delete_memory, compact=True).pack(side="left", padx=8)
        self.memory_tree = ttk.Treeview(
            inner, columns=("id", "note", "date"), show="headings"
        )
        for col, title in (("id", "ID"), ("note", "MEMORY"), ("date", "SAVED")):
            self.memory_tree.heading(col, text=title)
        self.memory_tree.column("id", width=55, stretch=False, anchor="center")
        self.memory_tree.column("note", width=520)
        self.memory_tree.column("date", width=135, stretch=False)
        self.memory_tree.pack(fill="both", expand=True)
        self._refresh_memories()

    def _refresh_memories(self):
        if not hasattr(self, "memory_tree") or not self.memory_tree.winfo_exists():
            return
        for item in self.memory_tree.get_children():
            self.memory_tree.delete(item)
        rows = self.runtime.store.query(
            "SELECT id,content,at FROM memories ORDER BY id DESC", fetch=True
        )
        for mid, note, stamp in rows:
            self.memory_tree.insert(
                "", "end", iid=str(mid),
                values=(mid, note, time.strftime("%d %b %Y", time.localtime(stamp)))
            )

    def _add_memory(self):
        note = simpledialog.askstring(
            "Add memory", "What should JARVIS remember?", parent=self.root
        )
        if note and note.strip():
            try:
                self.runtime.store.query(
                    "INSERT INTO memories(content,at) VALUES(?,?)",
                    (note.strip()[:1000], time.time())
                )
            except Exception as exc:
                messagebox.showerror("Memory", str(exc))
            self._refresh_memories()

    def _delete_memory(self):
        selected = self.memory_tree.selection()
        if not selected:
            return
        if not messagebox.askyesno(
            "Delete memory", "Delete the selected memory item?"
        ):
            return
        for item in selected:
            self.runtime.store.query(
                "DELETE FROM memories WHERE id=?", (int(item),)
            )
        self._refresh_memories()

    def _page_tasks(self):
        self._page_intro(
            "Your tasks",
            "A focused place to capture what needs to get done."
        )
        card, inner = self._card(self.page_frame, 14)
        card.pack(fill="both", expand=True)
        actions = tk.Frame(inner, bg=SURFACE)
        actions.pack(fill="x", pady=(0, 12))
        self._button(actions, "+  New task", self._add_task, True, compact=True).pack(side="left")
        self._button(actions, "Toggle complete", self._complete_task, compact=True).pack(side="left", padx=8)
        self._button(actions, "Delete", self._delete_task, compact=True).pack(side="left")
        self.task_tree = ttk.Treeview(
            inner, columns=("state", "task"), show="headings"
        )
        self.task_tree.heading("state", text="STATUS")
        self.task_tree.heading("task", text="TASK")
        self.task_tree.column("state", width=120, stretch=False, anchor="center")
        self.task_tree.column("task", width=600)
        self.task_tree.pack(fill="both", expand=True)
        self._refresh_tasks()

    def _refresh_tasks(self):
        if not hasattr(self, "task_tree") or not self.task_tree.winfo_exists():
            return
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)
        rows = self.runtime.store.query(
            "SELECT id,title,done FROM tasks ORDER BY done ASC,id DESC",
            fetch=True
        )
        for tid, title, done in rows:
            self.task_tree.insert(
                "", "end", iid=str(tid),
                values=("✓  Complete" if done else "○  Open", title)
            )

    def _add_task(self):
        title = simpledialog.askstring(
            "New task", "What needs to be done?", parent=self.root
        )
        if title and title.strip():
            self.runtime.store.query(
                "INSERT INTO tasks(title,done,at) VALUES(?,0,?)",
                (title.strip()[:300], time.time())
            )
            self._refresh_tasks()

    def _complete_task(self):
        for item in self.task_tree.selection():
            self.runtime.store.query(
                "UPDATE tasks SET done=1-done WHERE id=?", (int(item),)
            )
        self._refresh_tasks()

    def _delete_task(self):
        selected = self.task_tree.selection()
        if not selected:
            return
        if not messagebox.askyesno("Delete tasks", "Delete the selected task(s)?"):
            return
        for item in selected:
            self.runtime.store.query(
                "DELETE FROM tasks WHERE id=?", (int(item),)
            )
        self._refresh_tasks()

    def _page_providers(self):
        self._page_intro(
            "AI provider connections",
            "JARVIS can route requests across configured providers and fall back when one is unavailable."
        )
        pool = getattr(self.runtime.brain, "pool", None)
        providers = getattr(pool, "providers", []) if pool else []
        card, inner = self._card(self.page_frame, 14)
        card.pack(fill="x")
        self._label(inner, "CONNECTED PROVIDERS", 8, MUTED, "bold").pack(anchor="w", pady=(0, 9))
        if providers:
            for provider in providers:
                row = tk.Frame(inner, bg=SURFACE_ALT, highlightbackground=LINE, highlightthickness=1)
                row.pack(fill="x", pady=3)
                self._label(row, "●", 10, GREEN, "bold", bg=SURFACE_ALT).pack(side="left", padx=12, pady=10)
                self._label(row, provider.name, 9, TEXT, "bold", bg=SURFACE_ALT).pack(side="left", pady=10)
                self._label(
                    row, getattr(provider, "model", "Available"), 8,
                    MUTED, bg=SURFACE_ALT
                ).pack(side="right", padx=12, pady=10)
        else:
            self._label(
                inner, "No AI provider is connected yet.", 9, MUTED
            ).pack(anchor="w", pady=7)

        details, body = self._card(self.page_frame, 14)
        details.pack(fill="x", pady=(13, 0))
        self._label(body, "MANAGE CREDENTIALS", 8, MUTED, "bold").pack(anchor="w")
        self._label(
            body,
            "Provider API keys are kept in your private JARVIS data folder. "
            "Official Gemini, Copilot, Codex and Claude sign-in is handled by "
            "the first-run setup wizard. Credentials are never displayed here.",
            9, MUTED, justify="left", wraplength=760
        ).pack(anchor="w", pady=(6, 10))
        self._button(
            body, "Open private credentials file", self._open_env,
            compact=True
        ).pack(anchor="w")

    def _open_env(self):
        path = Path(
            os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
        ) / "JARVIS" / ".env"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            example = Path(__file__).resolve().parent / ".env.example"
            if example.exists():
                path.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
            else:
                path.write_text("# Add provider API keys here\n", encoding="utf-8")
        try:
            os.startfile(str(path))
        except Exception as exc:
            messagebox.showerror("Open credentials", str(exc))

    def _page_settings(self):
        self._page_intro(
            "Application settings",
            "Manage your local JARVIS installation and data."
        )
        card, inner = self._card(self.page_frame, 14)
        card.pack(fill="x")
        data_path = self.runtime.c.get("data_dir", "")
        rows = (
            ("Application", "JARVIS Native Desktop"),
            ("Interface", "Native Windows application"),
            ("Storage", "SQLite · Local device"),
            ("Data folder", data_path),
            ("Python runtime", os.sys.version.split()[0]),
        )
        for title, value in rows:
            row = tk.Frame(inner, bg=SURFACE)
            row.pack(fill="x", pady=7)
            self._label(row, title, 9, MUTED, bg=SURFACE).pack(side="left")
            self._label(
                row, value, 9, TEXT, bg=SURFACE, anchor="e",
                wraplength=500
            ).pack(side="right")
            tk.Frame(inner, bg=LINE, height=1).pack(fill="x", pady=(2, 1))
        self._button(
            inner, "Open data folder", self._open_data_folder,
            compact=True
        ).pack(anchor="w", pady=(10, 0))

        about, about_inner = self._card(self.page_frame, 14)
        about.pack(fill="x", pady=(13, 0))
        self._label(about_inner, "Designed to stay on your desktop", 10, TEXT, "bold").pack(anchor="w")
        self._label(
            about_inner,
            "JARVIS uses a native desktop interface. It does not rely on a "
            "browser dashboard, HTML frontend, Electron, webview, or batch "
            "launcher. Your conversations, memories and tasks are stored locally.",
            9, MUTED, justify="left", wraplength=760
        ).pack(anchor="w", pady=(5, 0))


    def _page_advanced(self):
        self._page_intro("Advanced capabilities", "JARVIS includes local knowledge retrieval, multi-agent planning, recurring workflows, declarative skills and permission-gated computer actions.")
        modules = (
            ("Multi-agent orchestration", "Planner, researcher, critic and writer roles run through your configured provider pool."),
            ("Document intelligence", "Import TXT, Markdown, RST, CSV and LOG files into a local searchable knowledge base."),
            ("Autonomous workflows", "SQLite-backed recurring prompts with pause, resume and delete controls."),
            ("Skills library", "Create reusable prompt skills. Skill installation does not execute arbitrary code."),
            ("Browser and desktop control", "Browser navigation and optional desktop actions require explicit approval."),
            ("Telegram and WhatsApp", "Official API adapters are available; add your own bot or Cloud API credentials.")
        )
        for title, detail in modules:
            card, inner = self._card(self.page_frame, 12)
            card.pack(fill="x", pady=4)
            self._label(inner, title, 10, TEXT, "bold").pack(anchor="w")
            self._label(inner, detail, 8, MUTED, wraplength=740, justify="left").pack(anchor="w", pady=(4,0))
        self._label(self.page_frame, "These are runtime foundations. Dedicated guided screens, inbound webhooks and unattended messaging remain future work.", 8, MUTED, wraplength=760, justify="left", bg=BG).pack(anchor="w", pady=12)


    def _page_knowledge(self):
        self._page_intro("Document knowledge", "Import text-based files. JARVIS retrieves relevant passages automatically in chat.")
        card, inner = self._card(self.page_frame, 14)
        card.pack(fill="both", expand=True)
        bar = tk.Frame(inner, bg=SURFACE); bar.pack(fill="x", pady=(0, 10))
        self._button(bar, "Import documents", self._import_knowledge, True, compact=True).pack(side="left")
        self._button(bar, "Remove selected", self._remove_knowledge, compact=True).pack(side="left", padx=8)
        self.knowledge_tree = ttk.Treeview(inner, columns=("path", "added"), show="headings")
        self.knowledge_tree.heading("path", text="DOCUMENT"); self.knowledge_tree.heading("added", text="ADDED")
        self.knowledge_tree.column("path", width=540); self.knowledge_tree.column("added", width=150)
        self.knowledge_tree.pack(fill="both", expand=True); self._refresh_knowledge()

    def _refresh_knowledge(self):
        if not hasattr(self, "knowledge_tree") or not self.knowledge_tree.winfo_exists(): return
        for item in self.knowledge_tree.get_children(): self.knowledge_tree.delete(item)
        for ident, title, path, stamp in self.knowledge.list_documents():
            self.knowledge_tree.insert("", "end", iid=str(ident), values=(title, time.strftime("%d %b %Y", time.localtime(stamp))))

    def _import_knowledge(self):
        paths = filedialog.askopenfilenames(parent=self.root, title="Import documents", filetypes=[("Text documents", "*.txt *.md *.rst *.csv *.log")])
        for path in paths:
            try:
                item = self.knowledge.add_file(path)
                messagebox.showinfo("Document imported", item["title"] + " · " + str(item["chunks"]) + " sections", parent=self.root)
            except Exception as exc: messagebox.showerror("Document import", str(exc), parent=self.root)
        self._refresh_knowledge()

    def _remove_knowledge(self):
        for item in self.knowledge_tree.selection(): self.knowledge.remove(int(item))
        self._refresh_knowledge()

    def _page_automation(self):
        self._page_intro("Scheduled workflows", "Recurring prompts are stored locally and run through your configured AI provider.")
        card, inner = self._card(self.page_frame, 14); card.pack(fill="both", expand=True)
        bar = tk.Frame(inner, bg=SURFACE); bar.pack(fill="x", pady=(0, 10))
        self._button(bar, "+ Add workflow", self._add_workflow, True, compact=True).pack(side="left")
        self._button(bar, "Pause / resume", self._toggle_workflow, compact=True).pack(side="left", padx=8)
        self._button(bar, "Delete", self._delete_workflow, compact=True).pack(side="left")
        self.workflow_tree = ttk.Treeview(inner, columns=("interval", "state", "next"), show="tree headings")
        self.workflow_tree.heading("#0", text="WORKFLOW"); self.workflow_tree.heading("interval", text="EVERY"); self.workflow_tree.heading("state", text="STATE"); self.workflow_tree.heading("next", text="NEXT RUN")
        self.workflow_tree.column("#0", width=280); self.workflow_tree.column("interval", width=90); self.workflow_tree.column("state", width=90); self.workflow_tree.column("next", width=170)
        self.workflow_tree.pack(fill="both", expand=True); self._refresh_workflows()

    def _refresh_workflows(self):
        if not hasattr(self, "workflow_tree") or not self.workflow_tree.winfo_exists(): return
        for item in self.workflow_tree.get_children(): self.workflow_tree.delete(item)
        for ident, name, prompt, interval, enabled, nxt, last in self.runtime.store.query("SELECT id,name,prompt,interval_seconds,enabled,next_run,last_run FROM workflows ORDER BY next_run", fetch=True):
            self.workflow_tree.insert("", "end", iid=ident, text=name, values=(str(interval // 60) + " min", "Enabled" if enabled else "Paused", time.strftime("%d %b %H:%M", time.localtime(nxt))))

    def _ensure_scheduler_table(self):
        self.runtime.store.query("CREATE TABLE IF NOT EXISTS workflows(id TEXT PRIMARY KEY,name TEXT NOT NULL,prompt TEXT NOT NULL,interval_seconds INTEGER NOT NULL,enabled INTEGER NOT NULL DEFAULT 1,next_run REAL NOT NULL,last_run REAL)")

    def _add_workflow(self):
        name = simpledialog.askstring("New workflow", "Workflow name:", parent=self.root)
        if not name: return
        prompt = simpledialog.askstring("Workflow prompt", "What should JARVIS do each time?", parent=self.root)
        if not prompt: return
        minutes = simpledialog.askinteger("Schedule", "Repeat every how many minutes? (minimum 1)", minvalue=1, parent=self.root)
        if minutes is None: return
        self._ensure_scheduler_table()
        import uuid
        self.runtime.store.query("INSERT INTO workflows(id,name,prompt,interval_seconds,enabled,next_run) VALUES(?,?,?,?,1,?)", (uuid.uuid4().hex, name[:100], prompt[:4000], minutes * 60, time.time() + minutes * 60))
        self._refresh_workflows()

    def _toggle_workflow(self):
        self._ensure_scheduler_table()
        for ident in self.workflow_tree.selection():
            rows = self.runtime.store.query("SELECT enabled FROM workflows WHERE id=?", (ident,), fetch=True)
            if rows: self.runtime.store.query("UPDATE workflows SET enabled=? WHERE id=?", (1 - rows[0][0], ident))
        self._refresh_workflows()

    def _delete_workflow(self):
        for ident in self.workflow_tree.selection(): self.runtime.store.query("DELETE FROM workflows WHERE id=?", (ident,))
        self._refresh_workflows()

    def _page_skills(self):
        self._page_intro("Skills library", "Create reusable prompt instructions. Skills do not execute downloaded code.")
        card, inner = self._card(self.page_frame, 14); card.pack(fill="both", expand=True)
        bar = tk.Frame(inner, bg=SURFACE); bar.pack(fill="x", pady=(0, 10))
        self._button(bar, "+ Create skill", self._add_skill, True, compact=True).pack(side="left")
        self._button(bar, "Delete selected", self._delete_skill, compact=True).pack(side="left", padx=8)
        self.skill_tree = ttk.Treeview(inner, columns=("description", "version"), show="tree headings")
        self.skill_tree.heading("#0", text="SKILL"); self.skill_tree.heading("description", text="DESCRIPTION"); self.skill_tree.heading("version", text="VERSION")
        self.skill_tree.column("#0", width=190); self.skill_tree.column("description", width=420); self.skill_tree.column("version", width=80)
        self.skill_tree.pack(fill="both", expand=True); self._refresh_skills()

    def _refresh_skills(self):
        if not hasattr(self, "skill_tree") or not self.skill_tree.winfo_exists(): return
        for item in self.skill_tree.get_children(): self.skill_tree.delete(item)
        for index, skill in enumerate(self.skills.list()):
            self.skill_tree.insert("", "end", iid=str(index), text=skill["name"], values=(skill.get("description", ""), skill.get("version", "1.0")))

    def _add_skill(self):
        name = simpledialog.askstring("Create skill", "Skill name:", parent=self.root)
        if not name: return
        prompt = simpledialog.askstring("Skill instructions", "What should this skill instruct the assistant to do?", parent=self.root)
        if not prompt: return
        try: self.skills.install({"name": name, "prompt": prompt}); self._refresh_skills()
        except Exception as exc: messagebox.showerror("Skill", str(exc), parent=self.root)

    def _delete_skill(self):
        selected = self.skill_tree.selection()
        if not selected: return
        skill = self.skills.list()[int(selected[0])]
        self.skills.remove(skill["name"]); self._refresh_skills()

    def _page_computer(self):
        self._page_intro("Browser control", "Opening a website always requires a fresh approval.")
        card, inner = self._card(self.page_frame, 16); card.pack(fill="x")
        self._label(inner, "HTTP / HTTPS ADDRESS", 8, MUTED, "bold").pack(anchor="w")
        self.url_entry = tk.Entry(inner, font=(FONT, 10), relief="solid", bd=1)
        self.url_entry.pack(fill="x", pady=(7, 10)); self.url_entry.insert(0, "https://")
        self._button(inner, "Open with approval", self._open_approved_url, True, compact=True).pack(anchor="w")
        tk.Frame(inner, bg=LINE, height=1).pack(fill="x", pady=14)
        self._label(inner, "DESKTOP CONTROL", 8, MUTED, "bold").pack(anchor="w", pady=(0,8))
        controls = tk.Frame(inner, bg=SURFACE); controls.pack(fill="x")
        self._button(controls, "Capture screenshot", self._capture_screen, compact=True).pack(side="left")
        self._button(controls, "Click coordinates", self._desktop_click, compact=True).pack(side="left", padx=7)
        self._button(controls, "Type text", self._desktop_type, compact=True).pack(side="left")
        self._label(inner, "Requires optional pyautogui. Every capture, click and typing action prompts for approval.", 8, MUTED, wraplength=720, justify="left").pack(anchor="w", pady=(12, 0))

    def _computer_controller(self):
        gate = PermissionGate(lambda action, details: messagebox.askyesno("JARVIS permission", "Allow this action?\n\n" + action + "\n" + details[:400], parent=self.root))
        return ComputerController(gate)

    def _capture_screen(self):
        try:
            shot = self._computer_controller().screenshot()
            target = filedialog.asksaveasfilename(parent=self.root, title="Save screenshot", defaultextension=".png", filetypes=[("PNG image", "*.png")])
            if target: shot.save(target); messagebox.showinfo("Screenshot", "Screenshot saved.", parent=self.root)
        except Exception as exc: messagebox.showerror("Screenshot", str(exc), parent=self.root)

    def _desktop_click(self):
        x = simpledialog.askinteger("Desktop click", "Screen X coordinate:", minvalue=0, parent=self.root)
        if x is None: return
        y = simpledialog.askinteger("Desktop click", "Screen Y coordinate:", minvalue=0, parent=self.root)
        if y is None: return
        try: self._computer_controller().click(x, y); messagebox.showinfo("Desktop", "Click action completed.", parent=self.root)
        except Exception as exc: messagebox.showerror("Desktop", str(exc), parent=self.root)

    def _desktop_type(self):
        value = simpledialog.askstring("Desktop typing", "Text to type (max 2,000 characters):", parent=self.root)
        if not value: return
        try: self._computer_controller().type_text(value); messagebox.showinfo("Desktop", "Typing action completed.", parent=self.root)
        except Exception as exc: messagebox.showerror("Desktop", str(exc), parent=self.root)

    def _open_approved_url(self):
        gate = PermissionGate(lambda action, details: messagebox.askyesno("JARVIS permission", "Allow this action?\n\n" + action + "\n" + details[:400], parent=self.root))
        try: ComputerController(gate).open_url(self.url_entry.get().strip())
        except Exception as exc: messagebox.showerror("Browser action", str(exc), parent=self.root)

    def _page_integrations(self):
        self._page_intro("Messaging integrations", "Use official provider APIs and keep tokens in your private credentials file.")
        card, inner = self._card(self.page_frame, 16); card.pack(fill="x")
        self._label(inner, "TELEGRAM BOT", 10, TEXT, "bold").pack(anchor="w")
        self._label(inner, "Create a bot with Telegram BotFather, then add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to %APPDATA%\\JARVIS\\.env.", 9, MUTED, wraplength=730, justify="left").pack(anchor="w", pady=(4, 14))
        self._label(inner, "WHATSAPP CLOUD API", 10, TEXT, "bold").pack(anchor="w")
        self._label(inner, "Add WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID and WHATSAPP_API_VERSION to your private .env file. Meta business permissions may be required.", 9, MUTED, wraplength=730, justify="left").pack(anchor="w", pady=(4, 14))
        buttons = tk.Frame(inner, bg=SURFACE); buttons.pack(fill="x")
        self._button(buttons, "Open credentials", self._open_env, compact=True).pack(side="left")
        self._button(buttons, "Send Telegram test", self._send_telegram_test, compact=True).pack(side="left", padx=7)
        self._button(buttons, "Send WhatsApp test", self._send_whatsapp_test, compact=True).pack(side="left")
        self._label(inner, "Inbound webhook hosting and unattended sending are not enabled. Test messages are sent only after you click a button and confirm the destination.", 8, MUTED, wraplength=730, justify="left").pack(anchor="w", pady=(12, 0))

    def _send_telegram_test(self):
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        if not token:
            messagebox.showinfo("Telegram", "Add TELEGRAM_BOT_TOKEN to your private credentials file first.", parent=self.root); return
        chat = simpledialog.askstring("Telegram test", "Telegram chat ID:", parent=self.root)
        if not chat: return
        body = simpledialog.askstring("Telegram test", "Message to send:", initialvalue="JARVIS connection test", parent=self.root)
        if not body: return
        try:
            result = TelegramBot(token).send(chat, body)
            messagebox.showinfo("Telegram", "Message sent." if result.get("ok") else str(result), parent=self.root)
        except Exception as exc: messagebox.showerror("Telegram", str(exc), parent=self.root)

    def _send_whatsapp_test(self):
        token = os.environ.get("WHATSAPP_ACCESS_TOKEN", "")
        phone_id = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")
        if not token or not phone_id:
            messagebox.showinfo("WhatsApp", "Add WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID to your private credentials file first.", parent=self.root); return
        recipient = simpledialog.askstring("WhatsApp test", "Recipient phone number with country code:", parent=self.root)
        if not recipient: return
        body = simpledialog.askstring("WhatsApp test", "Message to send:", initialvalue="JARVIS connection test", parent=self.root)
        if not body: return
        version = os.environ.get("WHATSAPP_API_VERSION", "v21.0")
        try:
            WhatsAppCloud(token, phone_id, version).send(recipient, body)
            messagebox.showinfo("WhatsApp", "Message accepted by the WhatsApp API.", parent=self.root)
        except Exception as exc: messagebox.showerror("WhatsApp", str(exc), parent=self.root)

    def _page_intro(self, title, subtitle):
        intro = tk.Frame(self.page_frame, bg=BG)
        intro.pack(fill="x", pady=(0, 15))
        self._label(intro, title, 15, TEXT, "bold", bg=BG).pack(anchor="w")
        self._label(intro, subtitle, 9, MUTED, bg=BG).pack(anchor="w", pady=(4, 0))

    def _open_data_folder(self):
        path = Path(
            self.runtime.c.get("data_dir", str(Path.home() / ".jarvis"))
        )
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(path))
        except Exception as exc:
            messagebox.showerror("Open folder", str(exc))

    def _animate_orb(self):
        self.animation_phase += 0.055
        if hasattr(self, "orb_canvas") and self.orb_canvas.winfo_exists():
            canvas = self.orb_canvas
            size = canvas._orb_size
            pulse = 1.0 + 0.035 * math.sin(self.animation_phase)
            r = size * 0.5 * pulse
            canvas.coords(canvas._orb_items[0], size/2-r+5, size/2-r+5,
                          size/2+r-5, size/2+r-5)
            inner_r = size * (0.29 + 0.012 * math.sin(self.animation_phase * 1.4))
            canvas.coords(canvas._orb_items[1], size/2-inner_r, size/2-inner_r,
                          size/2+inner_r, size/2+inner_r)
            pool = getattr(self.runtime.brain, "pool", None)
            count = len(getattr(pool, "providers", [])) if pool else 0
            self.provider_badge.configure(
                text=f"●  {count} PROVIDER{'S' if count != 1 else ''}",
                fg=GREEN if count else MUTED
            )
        self.root.after(70, self._animate_orb)

    def _pump(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "answer":
                    self.busy = False
                    self.status_dot.configure(text="●  READY", fg=GREEN)
                    self._append_message("jarvis", payload)
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self.root.after(90, self._pump)

    def close(self):
        try:
            self.scheduler.stop()
            self.runtime.store.close()
        finally:
            self.root.destroy()


def main():
    root = tk.Tk()
    JarvisApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
