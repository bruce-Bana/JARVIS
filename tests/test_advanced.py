import tempfile
import unittest
from pathlib import Path
from jarvis import Store
from knowledge import KnowledgeBase
from skills import SkillRegistry
from permissions import ComputerController, PermissionGate, PermissionDenied
from autonomy import AgentOrchestrator, WorkflowScheduler

class AdvancedFeatureTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=Store(str(Path(self.tmp.name)/"test.sqlite3"))
    def tearDown(self):
        self.store.close(); self.tmp.cleanup()
    def test_knowledge_ingest_and_search(self):
        kb=KnowledgeBase(self.store)
        kb.add_text("notes.txt","JARVIS stores private project notes and retrieves relevant passages.")
        self.assertIn("private project notes",kb.context("private notes"))
    def test_skill_registry_is_declarative(self):
        reg=SkillRegistry(Path(self.tmp.name)/"skills")
        reg.install({"name":"Research Helper","prompt":"Compare sources and note uncertainty."})
        self.assertEqual(reg.get_prompt("Research Helper"),"Compare sources and note uncertainty.")
        self.assertTrue(reg.remove("Research Helper"))
    def test_computer_actions_require_permission(self):
        ctl=ComputerController(PermissionGate())
        with self.assertRaises(PermissionDenied): ctl.open_url("https://example.com")
    def test_unsafe_skill_name_rejected(self):
        reg=SkillRegistry(Path(self.tmp.name)/"skills")
        with self.assertRaises(ValueError): reg.install({"name":"../evil","prompt":"run"})
    def test_workflow_scheduler_persists_and_runs_due_jobs(self):
        calls=[]
        scheduler=WorkflowScheduler(self.store,lambda name,prompt:calls.append((name,prompt)))
        ident=scheduler.add("Daily check","Summarize tasks",60)
        self.store.query("UPDATE workflows SET next_run=0 WHERE id=?",(ident,))
        self.assertEqual(scheduler.run_due(),1)
        self.assertEqual(calls,[("Daily check","Summarize tasks")])
    def test_multi_agent_orchestration_returns_writer_pass(self):
        class FakePool:
            def ask(self,messages):
                role=messages[0]["content"].split("specialist in ")[-1].split(".")[0]
                return ("pass "+role,"test","model")
        result=AgentOrchestrator(FakePool()).run("Plan a project")
        self.assertIn("writer",result["agents"])
        self.assertEqual(result["final"],result["agents"]["writer"]["answer"])
if __name__=="__main__": unittest.main()
