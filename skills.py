"""Local-first skills registry. Skills are declarative prompts; arbitrary code is not executed."""
import json
import re
import time
from pathlib import Path

class SkillRegistry:
    def __init__(self, root):
        self.root=Path(root).expanduser()
        self.root.mkdir(parents=True,exist_ok=True)
    def install(self, manifest):
        if not isinstance(manifest,dict): raise ValueError("Skill manifest must be an object.")
        name=str(manifest.get("name","")).strip()
        prompt=str(manifest.get("prompt","")).strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{1,48}",name): raise ValueError("Skill name must be 2-49 safe characters.")
        if not prompt or len(prompt)>12000: raise ValueError("Skill prompt must contain 1-12,000 characters.")
        key=re.sub(r"[^a-z0-9]+","-",name.lower()).strip("-")
        record={"name":name,"description":str(manifest.get("description",""))[:300],"prompt":prompt,"version":str(manifest.get("version","1.0")),"installed_at":time.time()}
        path=self.root/(key+".json")
        temp=path.with_suffix(".tmp")
        temp.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding="utf-8")
        temp.replace(path)
        return record
    def list(self):
        result=[]
        for path in sorted(self.root.glob("*.json")):
            try:
                item=json.loads(path.read_text(encoding="utf-8"))
                if isinstance(item,dict) and item.get("name") and item.get("prompt"): result.append(item)
            except (OSError,ValueError): continue
        return result
    def get_prompt(self,name):
        for skill in self.list():
            if skill["name"].lower()==str(name).lower(): return skill["prompt"]
        raise KeyError(name)
    def remove(self,name):
        for path in self.root.glob("*.json"):
            try: item=json.loads(path.read_text(encoding="utf-8"))
            except (OSError,ValueError): continue
            if item.get("name","").lower()==str(name).lower():
                path.unlink(); return True
        return False
