"""FastAPI application: JWT-free revocable sessions, documents, SSE, analytics."""
import hashlib, json, os, re, time
from collections import defaultdict, deque
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Header, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import storage as st
from .engine import answer, summarize, practice
from .ingestion import parse, MAX_BYTES
st.init()
BASE=Path(__file__).resolve().parent
app=FastAPI(title="EduNexus AI",version="1.0.0",description="Source-grounded educational assistant with streaming and analytics.")
app.mount("/static",StaticFiles(directory=BASE/"static"),name="static")
limits=defaultdict(deque)
def rate(key,max_calls=15,window=60):
    now=time.monotonic();q=limits[key]
    while q and now-q[0]>window:q.popleft()
    if len(q)>=max_calls:raise HTTPException(429,"Too many requests. Try again shortly.")
    q.append(now)
def token(authorization:str=Header(default="")):
    if not authorization.startswith("Bearer "):raise HTTPException(401,"Sign in first.")
    return authorization[7:]
def current(t=Depends(token)):
    uid=st.authenticate(t)
    if uid is None:raise HTTPException(401,"Session expired or invalid.")
    return uid
class Credentials(BaseModel):
    username:str=Field(min_length=3,max_length=48)
    password:str=Field(min_length=8,max_length=128)
class Query(BaseModel):
    question:str=Field(min_length=2,max_length=1000)
    conversation:str=Field(default="default",max_length=100)
    documents:list[str]|None=None
class Selection(BaseModel):
    document:str
def safe_name(name):return re.sub(r"[^\w. ()-]","_",Path(name).name)[:150]
@app.get("/",include_in_schema=False)
def index():return FileResponse(BASE/"static"/"index.html")
@app.get("/health")
def health():return {"status":"ok","provider":os.getenv("LLM_PROVIDER","extractive"),"model":os.getenv("LLM_MODEL","none")}
@app.post("/api/register")
def register(body:Credentials,request:Request):
    rate(("auth",request.client.host),10)
    try:return st.register(body.username,body.password)
    except ValueError as e:raise HTTPException(400,str(e))
@app.post("/api/login")
def login(body:Credentials,request:Request):
    rate(("auth",request.client.host),10)
    try:return st.login(body.username,body.password)
    except ValueError as e:raise HTTPException(401,str(e))
@app.post("/api/logout")
def logout(t=Depends(token)):st.logout(t);return {"ok":True}
@app.get("/api/documents")
def docs(uid=Depends(current)):return st.documents(uid)
@app.post("/api/documents")
async def upload(file:UploadFile=File(...),uid=Depends(current)):
    rate(("upload",uid),15)
    name=safe_name(file.filename or "document")
    data=await file.read(MAX_BYTES+1)
    try:
        if len(st.documents(uid))>=40 and not any(d["name"]==name for d in st.documents(uid)):raise ValueError("Maximum 40 documents per account.")
        passages=parse(name,data);st.save_doc(uid,name,passages,hashlib.sha256(data).hexdigest())
    except ValueError as e:raise HTTPException(400,str(e))
    return {"name":name,"passages":len(passages)}
@app.post("/api/samples")
def load_samples(uid=Depends(current)):
    for f in sorted((BASE.parent/"samples").glob("*.txt")):
        data=f.read_bytes();st.save_doc(uid,f.name,parse(f.name,data),hashlib.sha256(data).hexdigest())
    return st.documents(uid)
@app.delete("/api/documents/{name}")
def delete(name:str,uid=Depends(current)):
    st.remove_doc(uid,name);return {"ok":True}
@app.get("/api/history/{conversation}")
def history(conversation:str,uid=Depends(current)):return st.history(uid,conversation)
def run_query(body,uid):
    start=time.perf_counter()
    passages=st.get_passages(uid,body.documents)
    history=st.history(uid,body.conversation)
    key=hashlib.sha256(json.dumps([body.question,body.documents,[p.id for p in passages],history,os.getenv("LLM_PROVIDER","extractive"),os.getenv("LLM_MODEL","")],sort_keys=True).encode()).hexdigest()
    r=st.cached(uid,key)
    hit=r is not None
    if hit:
        r["latency_ms"]=round((time.perf_counter()-start)*1000,2);r["cost_usd"]=0
    else:
        r=answer(body.question,passages,history)
        if r["status"] not in ("provider_fallback",):st.store_cache(uid,key,r)
    r["cached"]=hit
    st.message(uid,body.conversation,"user",body.question)
    st.message(uid,body.conversation,"assistant",r["answer"])
    st.record(uid,r,hit)
    return r
@app.post("/api/chat")
def chat(body:Query,uid=Depends(current)):
    rate(("chat",uid),40)
    return run_query(body,uid)
@app.post("/api/chat/stream")
def stream(body:Query,uid=Depends(current)):
    rate(("chat",uid),40)
    # Verify complete candidate first; never expose unchecked model tokens.
    def events():
        yield "data: "+json.dumps({"type":"status","text":"Retrieving and verifying source evidence…" },ensure_ascii=False)+"\n\n"
        r=run_query(body,uid)
        for i in range(0,len(r["answer"]),60):
            yield "data: "+json.dumps({"type":"delta","text":r["answer"][i:i+60]},ensure_ascii=False)+"\n\n"
        yield "data: "+json.dumps({"type":"done",**r},ensure_ascii=False)+"\n\n"
    return StreamingResponse(events(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
@app.post("/api/summarize")
def summary(body:Selection,uid=Depends(current)):
    p=st.get_passages(uid,[body.document])
    if not p:raise HTTPException(404,"Document not found.")
    return summarize(p)
@app.post("/api/practice")
def quiz(body:Selection,uid=Depends(current)):
    p=st.get_passages(uid,[body.document])
    if not p:raise HTTPException(404,"Document not found.")
    return practice(p)
@app.get("/api/analytics")
def analytics(uid=Depends(current)):return st.statistics(uid)
