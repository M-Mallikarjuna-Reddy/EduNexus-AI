"""Run Gradio application and verify its callbacks against the real FastAPI service."""
import os,sys,tempfile,subprocess,time
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ["GRADIO_ANALYTICS_ENABLED"]="False"
os.environ["EDUNEXUS_API"]="http://127.0.0.1:8766"
with tempfile.TemporaryDirectory() as tmp:
    env={**os.environ,"DATABASE_PATH":str(Path(tmp)/"test.db"),"LLM_PROVIDER":"extractive"}
    api=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8766"],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            try:
                if httpx.get(os.environ["EDUNEXUS_API"]+"/health").status_code==200:break
            except Exception:time.sleep(.1)
        import gradio_app as ui
        _,url,_=ui.demo.launch(server_name="127.0.0.1",server_port=7861,prevent_thread_lock=True,quiet=True)
        config=httpx.get(url+"config").json()
        assert config["title"]=="EduNexus AI",config.get("title")
        t,status,conversation,h=ui.sign_in("gradio_demo","OnlyLocalTest123",True)
        _,status=ui.samples(t)
        assert "three sample" in status
        out=list(ui.respond("What is a deadlock?",h,t,conversation,None))[-1][0][-1]["content"]
        assert "indefinitely" in out and "page 2" in out
        assert "program in execution" in ui.study(t,"Operating_Systems.txt","summarize")
        assert "**5." in ui.study(t,"Operating_Systems.txt","practice")
        ui.demo.close()
        print("PASS: Gradio 5 runtime launched; /config, registration, sample loading, streamed chat with citation, summary and five practice questions.")
    finally:
        api.terminate();api.wait(timeout=15)
