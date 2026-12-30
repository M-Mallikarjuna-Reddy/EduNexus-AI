"""Exercise actual local HTTP adapters with a mock provider, not a model."""
import json,os,sys,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.engine import answer,chunk_pages
p=chunk_pages("study.txt",["A mutex permits only one thread at a time to enter a critical section."])
good="A mutex permits only one thread at a time to enter a critical section. [1]"
class MockProvider(BaseHTTPRequestHandler):
    candidate=good
    def log_message(self,*args):pass
    def do_POST(self):
        payload=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert payload["messages"][0]["role"]=="system"
        assert "SOURCE DATA" in payload["messages"][1]["content"]
        if self.path=="/api/chat":
            data='\n'.join([json.dumps({"message":{"content":MockProvider.candidate},"done":False}),json.dumps({"done":True,"prompt_eval_count":100,"eval_count":20})])+'\n'
            content_type="application/x-ndjson"
        elif self.path=="/v1/chat/completions":
            assert self.headers["Authorization"]=="Bearer synthetic-test-token"
            data=json.dumps({"choices":[{"message":{"content":MockProvider.candidate}}],"usage":{"prompt_tokens":100,"completion_tokens":20}})
            content_type="application/json"
        else:
            self.send_error(404);return
        self.send_response(200);self.send_header("Content-Type",content_type);self.end_headers();self.wfile.write(data.encode())
server=ThreadingHTTPServer(("127.0.0.1",0),MockProvider)
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    for name,path in [("ollama",""),("openai-compatible","/v1")]:
        values={"LLM_PROVIDER":name,"LLM_BASE_URL":f"http://127.0.0.1:{server.server_port}{path}","LLM_MODEL":"synthetic-test-model","LLM_API_KEY":"synthetic-test-token","INPUT_USD_PER_MILLION":"1","OUTPUT_USD_PER_MILLION":"2"}
        with patch.dict(os.environ,values):
            MockProvider.candidate=good
            r=answer("What does a mutex permit?",p)
            assert r["mode"]=="synthetic-test-model" and r["answer"]==good,(name,r)
            assert r["input_tokens"]==100 and r["output_tokens"]==20 and r["token_metric"]=="provider" and r["cost_usd"]==.00014,r
            MockProvider.candidate="A mutex permits 987654 threads to enter a critical section. [1]"
            r=answer("What does a mutex permit?",p)
            assert r["status"]=="guardrail_fallback" and "987654" not in r["answer"] and r["cost_usd"]==.00014,r
            MockProvider.candidate=""
            r=answer("What does a mutex permit?",p)
            assert r["status"]=="guardrail_fallback" and r["answer"],r
            print(f"PASS [{name} simulated provider]: request format, response parsing, usage/cost, hallucinated number rejection, empty response fallback.")
finally:server.shutdown();server.server_close()
