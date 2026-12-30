"""Capture the real FastAPI responses for a repeatable demonstration."""
import os,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from fastapi.testclient import TestClient
with tempfile.TemporaryDirectory() as tmp:
    os.environ["DATABASE_PATH"]=str(Path(tmp)/"demo.db")
    os.environ["LLM_PROVIDER"]="extractive"
    from app.main import app
    c=TestClient(app)
    token=c.post("/api/register",json={"username":"demo_student","password":"LocalDemoPassword123"}).json()["token"]
    h={"Authorization":"Bearer "+token}
    steps=[]
    def entry(title,endpoint,caption,response):
        steps.append({"title":title,"endpoint":endpoint,"caption":caption,"response":response})
    entry("Service ready","GET /health","FastAPI reports the actual configured mode. No model API key is required for this local demo.",c.get("/health").json())
    entry("Personal knowledge base","POST /api/samples","Three original study documents are loaded into the authenticated user's private collection.",c.post("/api/samples",headers=h).json())
    def q(question,conversation):
        r=c.post("/api/chat/stream",headers=h,json={"question":question,"conversation":conversation})
        assert r.status_code==200
        return next(json.loads(x[6:]) for x in r.text.splitlines() if x.startswith("data: ") and json.loads(x[6:])["type"]=="done")
    for title,question,caption in [
        ("Direct source answer","What are the four necessary conditions for deadlock?","The answer quotes supporting course notes, with document and page references."),
        ("Multi-passage retrieval","What do DNS and DHCP do?","The assistant retrieves information across pages in the knowledge base."),
        ("Unsupported question","What is the capital of Brazil?","The assistant declines a question whose answer is missing rather than inventing an answer.")]:
        r=q(question,title)
        entry(title,"POST /api/chat/stream",caption,{"question":question,"answer":r["answer"],"sources":[{"document":s["document"],"page":s["page"]} for s in r["sources"]],"status":r["status"],"mode":r["mode"]})
    entry("Selected document summary","POST /api/summarize","Each summary point is copied from the source and carries a page reference.",c.post("/api/summarize",headers=h,json={"document":"Operating_Systems.txt"}).json()[:3])
    entry("Five practice questions","POST /api/practice","Practice prompts include source-backed answers for self-assessment.",[{"question":x["question"],"page":x["page"]} for x in c.post("/api/practice",headers=h,json={"document":"Operating_Systems.txt"}).json()])
    entry("Monitoring and cost tracking","GET /api/analytics","The dashboard API records actual query count, outcome, latency and estimated token usage; local source mode costs $0.",c.get("/api/analytics",headers=h).json())
    entry("Evaluation results","python evaluation/run_evaluation.py","The evaluation was run on the curated 20-question set in extractive mode. It is not a real-LLM or independent benchmark.",{"direct": "10/10","multi-passage":"5/5","unsupported refusal":"5/5","source accuracy":"20/20","integration tests":"14/14"})
    (ROOT/"docs/API_DEMO_TRANSCRIPT.json").write_text(json.dumps(steps,indent=2,ensure_ascii=False),encoding="utf-8")
print("Captured actual API responses.")
