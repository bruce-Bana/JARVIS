"""Autonomous planning primitives: bounded multi-agent runs and persistent schedules."""
import json
import threading
import time
import uuid

class AgentOrchestrator:
    """Runs specialist passes through the configured provider pool; no tool execution."""
    ROLES = {
        "planner": "Break the request into a concise, ordered plan. Do not claim actions were executed.",
        "researcher": "Analyze the request, identify assumptions and missing facts, and provide evidence-aware findings.",
        "critic": "Review the draft for errors, omissions, risks and unsupported claims.",
        "writer": "Produce the final useful response, incorporating the plan, analysis and critique."
    }
    def __init__(self, provider_pool, max_rounds=4):
        self.pool = provider_pool
        self.max_rounds = max(1, min(int(max_rounds), 4))
    def run(self, task, progress=None):
        task = str(task).strip()
        if not task:
            raise ValueError("A task is required.")
        outputs = {}
        order = list(self.ROLES)[:self.max_rounds]
        for role in order:
            if progress:
                progress(role)
            context = [{"role":"system","content":"You are one specialist in JARVIS multi-agent orchestration. "+self.ROLES[role]},
                       {"role":"user","content":"Original task:\n"+task+"\n\nPrior specialist outputs:\n"+json.dumps(outputs,ensure_ascii=False)}]
            answer, provider, model = self.pool.ask(context)
            outputs[role] = {"answer":answer,"provider":provider,"model":model}
        return {"task":task,"agents":outputs,"final":outputs.get("writer", outputs[order[-1]])["answer"]}

class WorkflowScheduler:
    """SQLite-backed due-time scheduler. Callbacks are supplied by the desktop app."""
    def __init__(self, store, callback, poll_seconds=15):
        self.store, self.callback = store, callback
        self.poll_seconds = max(3, int(poll_seconds))
        self.stop_event = threading.Event()
        self.thread = None
        self.store.query("CREATE TABLE IF NOT EXISTS workflows(id TEXT PRIMARY KEY,name TEXT NOT NULL,prompt TEXT NOT NULL,interval_seconds INTEGER NOT NULL,enabled INTEGER NOT NULL DEFAULT 1,next_run REAL NOT NULL,last_run REAL)")
    def add(self, name, prompt, interval_seconds):
        interval = int(interval_seconds)
        if interval < 60:
            raise ValueError("Workflow interval must be at least 60 seconds.")
        ident = uuid.uuid4().hex
        self.store.query("INSERT INTO workflows(id,name,prompt,interval_seconds,enabled,next_run) VALUES(?,?,?,?,1,?)",
                         (ident,str(name)[:100],str(prompt)[:4000],interval,time.time()+interval))
        return ident
    def list(self):
        return self.store.query("SELECT id,name,prompt,interval_seconds,enabled,next_run,last_run FROM workflows ORDER BY next_run",fetch=True)
    def set_enabled(self, ident, enabled):
        self.store.query("UPDATE workflows SET enabled=? WHERE id=?",(int(bool(enabled)),ident))
    def delete(self, ident):
        self.store.query("DELETE FROM workflows WHERE id=?",(ident,))
    def run_due(self):
        now=time.time()
        due=self.store.query("SELECT id,name,prompt,interval_seconds FROM workflows WHERE enabled=1 AND next_run<=? ORDER BY next_run LIMIT 10",(now,),fetch=True)
        for ident,name,prompt,interval in due:
            # Advance before callback to prevent duplicate runs after callback failure.
            self.store.query("UPDATE workflows SET next_run=?,last_run=? WHERE id=?",(now+interval,now,ident))
            self.callback(name,prompt)
        return len(due)
    def start(self):
        if self.thread and self.thread.is_alive(): return
        self.stop_event.clear()
        def loop():
            while not self.stop_event.wait(self.poll_seconds):
                try: self.run_due()
                except Exception: pass
        self.thread=threading.Thread(target=loop,name="JARVIS-WorkflowScheduler",daemon=True)
        self.thread.start()
    def stop(self):
        self.stop_event.set()
        if self.thread and self.thread.is_alive(): self.thread.join(timeout=2)
