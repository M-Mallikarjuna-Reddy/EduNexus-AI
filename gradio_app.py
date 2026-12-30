"""Optional Gradio chat interface. Start FastAPI first, then run this file."""
import os, json
from pathlib import Path
import uuid
import httpx
import gradio as gr

BASE=os.getenv("EDUNEXUS_API","http://127.0.0.1:8000").rstrip("/")
def call(path,token=None,method="GET",**kwargs):
    with httpx.Client(timeout=90) as client:
        r=client.request(method,BASE+path,headers={"Authorization":"Bearer "+token} if token else {},**kwargs)
        if not r.is_success:
            raise gr.Error(str(r.json().get("detail","Request failed")))
        return r.json()
def sign_in(user,password,create):
    data=call("/api/register" if create else "/api/login",method="POST",json={"username":user,"password":password})
    return data["token"],f"Signed in as {data['username']}",str(uuid.uuid4()),[]
def choices(token):
    return gr.update(choices=[d["name"] for d in call("/api/documents",token)],value=None)
def samples(token):
    call("/api/samples",token,method="POST")
    return choices(token),"Loaded three sample course notes."
def upload(file,token):
    if not file:raise gr.Error("Choose a file.")
    p=Path(file)
    with p.open("rb") as f:call("/api/documents",token,method="POST",files={"file":(p.name,f)})
    return choices(token),"Document uploaded."
def respond(q,h,token,conversation,doc):
    if not token:raise gr.Error("Sign in first.")
    h=list(h or [])+[{"role":"user","content":q},{"role":"assistant","content":""}]
    yield h,""
    chunks=[]
    with httpx.stream("POST",BASE+"/api/chat/stream",headers={"Authorization":"Bearer "+token},json={"question":q,"conversation":conversation,"documents":[doc] if doc else None},timeout=90) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line.startswith("data: "):continue
            d=json.loads(line[6:])
            if d["type"]=="delta":
                chunks.append(d["text"]);h[-1]["content"]="".join(chunks);yield h,""
            if d["type"]=="done":
                citations="\n\n".join(f"[{i}] {s['document']} — page {s['page']}: {s['quote']}" for i,s in enumerate(d["sources"],1))
                h[-1]["content"]="".join(chunks)+("\n\nSources:\n"+citations if citations else ""); yield h,""
def study(token,doc,mode):
    if not doc:raise gr.Error("Select a document.")
    data=call("/api/"+mode,token,method="POST",json={"document":doc})
    if mode=="summarize":return "\n\n".join(f"- {x['point']} ({x['document']}, p. {x['page']})" for x in data)
    return "\n\n".join(f"**{i}. {x['question']}**\n\nAnswer: {x['answer']} ({x['document']}, p. {x['page']})" for i,x in enumerate(data,1))
with gr.Blocks(title="EduNexus AI") as demo:
    gr.Markdown("# EduNexus AI\nDocument-grounded study assistant")
    token=gr.State("");conversation=gr.State("")
    with gr.Row():
        user=gr.Textbox(label="Username");password=gr.Textbox(label="Password",type="password");create=gr.Checkbox(label="Create new account")
        signin=gr.Button("Sign in",variant="primary")
    status=gr.Markdown("Sign in to use your personal document collection.")
    with gr.Row():
        load=gr.Button("Load three sample notes");file=gr.File(label="Upload PDF, text or image",type="filepath");add=gr.Button("Upload")
    doc=gr.Dropdown(label="Source scope (empty = all documents)",choices=[],allow_custom_value=False)
    chatbot=gr.Chatbot(label="Assistant",type="messages")
    question=gr.Textbox(label="Question",placeholder="What is a deadlock?");send=gr.Button("Send",variant="primary");new=gr.Button("New chat")
    with gr.Row():
        summary=gr.Button("Summarize selected document");quiz=gr.Button("Generate five practice questions")
    study_result=gr.Markdown()
    signin.click(sign_in,[user,password,create],[token,status,conversation,chatbot]).then(choices,token,doc)
    load.click(samples,token,[doc,status]);add.click(upload,[file,token],[doc,status])
    send.click(respond,[question,chatbot,token,conversation,doc],[chatbot,question]);question.submit(respond,[question,chatbot,token,conversation,doc],[chatbot,question])
    new.click(lambda: (str(uuid.uuid4()),[]),None,[conversation,chatbot])
    doc.change(lambda: (str(uuid.uuid4()),[]),None,[conversation,chatbot])
    summary.click(lambda t,d:study(t,d,"summarize"),[token,doc],study_result)
    quiz.click(lambda t,d:study(t,d,"practice"),[token,doc],study_result)
if __name__=="__main__":demo.launch(server_name="127.0.0.1",server_port=7860)
