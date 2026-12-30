"""Run a real headless browser walkthrough, assert behavior, capture demo frames."""
import os,subprocess,sys,tempfile,time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    env={**os.environ,"DATABASE_PATH":str(Path(tmp)/"demo.db"),"LLM_PROVIDER":"extractive"}
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8765"],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            try:
                if httpx.get("http://127.0.0.1:8765/health").status_code==200:break
            except Exception:time.sleep(.1)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1440,"height":900},device_scale_factor=1)
            page.goto("http://127.0.0.1:8765")
            page.screenshot(path=str(ROOT/"docs/demo-login.png"))
            page.locator("#switch-auth").click();page.locator("#username").fill("demo_student");page.locator("#password").fill("OnlyForLocalDemo123");page.locator("#auth-submit").click();page.locator("#workspace").wait_for(state="visible")
            page.locator("#sample").click();page.wait_for_function("document.querySelector('#doc-count').textContent==='3'")
            page.locator("#toast").wait_for(state="hidden",timeout=7000)
            page.screenshot(path=str(ROOT/"docs/demo-home.png"))
            def ask(q):
                page.locator("#question").fill(q);page.locator("#send").click();page.wait_for_function("!document.querySelector('#send').disabled")
            ask("What are the four necessary conditions for deadlock?")
            assert "circular wait" in page.locator("#messages").inner_text()
            assert "page 2" in page.locator("#messages").inner_text()
            page.screenshot(path=str(ROOT/"docs/demo-chat.png"))
            page.locator("#newchat").click();ask("What do DNS and DHCP do?")
            assert "domain names" in page.locator("#messages").inner_text() and "automatically assigns" in page.locator("#messages").inner_text()
            page.screenshot(path=str(ROOT/"docs/demo-multi.png"))
            page.locator("#newchat").click();ask("What is the capital of Brazil?")
            assert "couldn't find enough" in page.locator("#messages").inner_text()
            page.screenshot(path=str(ROOT/"docs/demo-refusal.png"))
            page.locator('[data-tab="library"]').click();page.locator(".document").filter(has_text="Operating_Systems").get_by_role("button",name="Summary").click();page.locator("#study-output").wait_for(state="visible");page.wait_for_timeout(350)
            assert "Source-based summary" in page.locator("#study-output").inner_text()
            page.screenshot(path=str(ROOT/"docs/demo-summary.png"),full_page=True)
            page.locator(".document").filter(has_text="Operating_Systems").get_by_role("button",name="Practice").click();page.wait_for_function("document.querySelector('#study-output').textContent.includes('Practice questions')")
            assert page.locator("#study-output li").count()==5
            page.screenshot(path=str(ROOT/"docs/demo-practice.png"),full_page=True)
            page.locator('[data-tab="analytics"]').click();page.wait_for_function("document.querySelectorAll('.metric').length===6")
            page.screenshot(path=str(ROOT/"docs/demo-analytics.png"))
            page.goto("http://127.0.0.1:8765/docs");page.wait_for_timeout(1000);page.screenshot(path=str(ROOT/"docs/demo-api.png"))
            browser.close()
            print("PASS: 8 browser checks; login, load samples, direct and multi-source answer, refusal, summary, 5 questions, analytics, API docs.")
    finally:
        proc.terminate();proc.wait(timeout=15)
