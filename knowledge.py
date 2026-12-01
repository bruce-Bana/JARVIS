"""Local document knowledge base with chunking and lexical retrieval (stdlib only)."""
import re
import time
from pathlib import Path

class KnowledgeBase:
    def __init__(self, store):
        self.store=store
        self.store.query("CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY,path TEXT UNIQUE,title TEXT,added REAL)")
        self.store.query("CREATE TABLE IF NOT EXISTS document_chunks(id INTEGER PRIMARY KEY,document_id INTEGER,chunk TEXT,FOREIGN KEY(document_id) REFERENCES documents(id))")
        self.store.query("CREATE INDEX IF NOT EXISTS idx_chunks_document ON document_chunks(document_id)")
    @staticmethod
    def _chunks(text, size=1100, overlap=140):
        text=re.sub(r"\s+"," ",text).strip()
        if not text: return []
        result=[]; start=0
        while start<len(text):
            end=min(len(text),start+size)
            if end<len(text):
                boundary=text.rfind(" ",start+size//2,end)
                if boundary>start: end=boundary
            result.append(text[start:end])
            if end>=len(text): break
            start=max(start+1,end-overlap)
        return result
    def add_text(self, path, text):
        source=str(Path(path).expanduser().resolve())
        chunks=self._chunks(text)
        if not chunks: raise ValueError("The document contains no readable text.")
        self.store.query("INSERT OR IGNORE INTO documents(path,title,added) VALUES(?,?,?)",(source,Path(source).name,time.time()))
        row=self.store.query("SELECT id FROM documents WHERE path=?",(source,),fetch=True)[0]
        doc_id=row[0]
        self.store.query("DELETE FROM document_chunks WHERE document_id=?",(doc_id,))
        for chunk in chunks:
            self.store.query("INSERT INTO document_chunks(document_id,chunk) VALUES(?,?)",(doc_id,chunk))
        return {"id":doc_id,"chunks":len(chunks),"title":Path(source).name}
    def add_file(self, path, max_bytes=8*1024*1024):
        p=Path(path).expanduser()
        if p.suffix.lower() not in {".txt",".md",".rst",".csv",".log"}:
            raise ValueError("Supported files: TXT, Markdown, RST, CSV and LOG. PDF/DOCX extraction is not enabled in this lightweight build.")
        if p.stat().st_size>max_bytes: raise ValueError("File exceeds the 8 MB import limit.")
        return self.add_text(str(p),p.read_text(encoding="utf-8-sig",errors="replace"))
    def search(self, query, limit=6):
        terms={t for t in re.findall(r"[a-zA-Z0-9_]{2,}",query.lower())}
        if not terms: return []
        rows=self.store.query("SELECT d.title,d.path,c.chunk FROM document_chunks c JOIN documents d ON d.id=c.document_id",fetch=True)
        scored=[]
        for title,path,chunk in rows:
            words=set(re.findall(r"[a-zA-Z0-9_]{2,}",chunk.lower()))
            score=len(terms & words)
            if score: scored.append((score,title,path,chunk))
        scored.sort(key=lambda x:(-x[0],x[1]))
        return [{"score":s,"title":t,"path":p,"text":c} for s,t,p,c in scored[:max(1,min(int(limit),20))]]
    def context(self, query, limit=5):
        return "\n\n".join("["+x["title"]+"] "+x["text"] for x in self.search(query,limit))
    def list_documents(self):
        return self.store.query("SELECT id,title,path,added FROM documents ORDER BY added DESC",fetch=True)
    def remove(self, ident):
        self.store.query("DELETE FROM document_chunks WHERE document_id=?",(int(ident),))
        self.store.query("DELETE FROM documents WHERE id=?",(int(ident),))
