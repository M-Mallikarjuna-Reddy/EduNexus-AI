"""Persistent, user-isolated SQLite storage and authentication."""
import sqlite3, os, json, time, secrets, hashlib, hmac
from contextlib import contextmanager
from pathlib import Path
from .engine import Passage
DB=os.getenv("DATABASE_PATH","data/edunexus.db")
@contextmanager
def db():
    Path(DB).parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(DB,timeout=15);conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:yield conn;conn.commit()
    finally:conn.close()
def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, salt TEXT, password TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, uid INTEGER REFERENCES users(id), expiry REAL);
        CREATE TABLE IF NOT EXISTS docs(uid INTEGER, name TEXT, content TEXT, sha TEXT, PRIMARY KEY(uid,name));
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,uid INTEGER,conversation TEXT,role TEXT,content TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS usage(id INTEGER PRIMARY KEY,uid INTEGER,created REAL,status TEXT,mode TEXT,input_tokens INTEGER,output_tokens INTEGER,cost REAL,latency REAL,cached INTEGER);
        CREATE TABLE IF NOT EXISTS cache(uid INTEGER,key TEXT,value TEXT,PRIMARY KEY(uid,key));
        """)
def hashpw(p,s):return hashlib.pbkdf2_hmac("sha256",p.encode(),bytes.fromhex(s),310000).hex()
def register(name,pw):
    if not 3<=len(name)<=48 or not name.replace("_","").replace("-","").isalnum():raise ValueError("Use 3–48 letters, numbers, hyphens or underscores.")
    if len(pw)<8 or len(pw)>128:raise ValueError("Password must have 8–128 characters.")
    salt=secrets.token_hex(16)
    with db() as c:
        try:c.execute("INSERT INTO users(username,salt,password) VALUES(?,?,?)",(name.lower(),salt,hashpw(pw,salt)))
        except sqlite3.IntegrityError:raise ValueError("Username is already taken.")
    return login(name,pw)
def login(name,pw):
    if len(pw)>128: raise ValueError("Invalid credentials.")
    with db() as c:
        u=c.execute("SELECT * FROM users WHERE username=?",(name.lower(),)).fetchone()
        dummy="0"*32
        hashed=hashpw(pw,u["salt"] if u else dummy)
        if not u or not hmac.compare_digest(hashed,u["password"]):raise ValueError("Invalid username or password.")
        token=secrets.token_urlsafe(32)
        c.execute("DELETE FROM sessions WHERE expiry<?",(time.time(),))
        c.execute("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),u["id"],time.time()+86400))
    return {"token":token,"username":name.lower()}
def authenticate(token):
    with db() as c:
        row=c.execute("SELECT uid FROM sessions WHERE token=? AND expiry>?",(hashlib.sha256(token.encode()).hexdigest(),time.time())).fetchone()
    return row["uid"] if row else None
def logout(token):
    with db() as c:c.execute("DELETE FROM sessions WHERE token=?",(hashlib.sha256(token.encode()).hexdigest(),))
def save_doc(uid,name,passages,sha):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO docs VALUES(?,?,?,?)",(uid,name,json.dumps([p.__dict__ for p in passages]),sha))
        c.execute("DELETE FROM cache WHERE uid=?",(uid,))
def documents(uid):
    with db() as c:rows=c.execute("SELECT name, content FROM docs WHERE uid=? ORDER BY name",(uid,)).fetchall()
    return [{"name":r["name"],"passages":len(json.loads(r["content"])),"pages":len({p["page"] for p in json.loads(r["content"])})} for r in rows]
def get_passages(uid,names=None):
    with db() as c:rows=c.execute("SELECT name,content FROM docs WHERE uid=? ORDER BY name",(uid,)).fetchall()
    return [Passage(**p) for r in rows if names is None or r["name"] in names for p in json.loads(r["content"])]
def remove_doc(uid,name):
    with db() as c:
        c.execute("DELETE FROM docs WHERE uid=? AND name=?",(uid,name))
        c.execute("DELETE FROM cache WHERE uid=?",(uid,))
def history(uid,conversation):
    with db() as c:rows=c.execute("SELECT role,content FROM messages WHERE uid=? AND conversation=? ORDER BY id DESC LIMIT 12",(uid,conversation)).fetchall()
    return [dict(r) for r in reversed(rows)]
def message(uid,conversation,role,content):
    with db() as c:c.execute("INSERT INTO messages(uid,conversation,role,content,created) VALUES(?,?,?,?,?)",(uid,conversation,role,content,time.time()))
def cached(uid,key):
    with db() as c:r=c.execute("SELECT value FROM cache WHERE uid=? AND key=?",(uid,key)).fetchone()
    return json.loads(r["value"]) if r else None
def store_cache(uid,key,value):
    with db() as c:c.execute("INSERT OR REPLACE INTO cache VALUES(?,?,?)",(uid,key,json.dumps(value)))
def record(uid,r,cached=False):
    with db() as c:c.execute("INSERT INTO usage(uid,created,status,mode,input_tokens,output_tokens,cost,latency,cached) VALUES(?,?,?,?,?,?,?,?,?)",(uid,time.time(),r["status"],r["mode"],0 if cached else r["input_tokens"],0 if cached else r["output_tokens"],0 if cached else r["cost_usd"],r["latency_ms"],int(cached)))
def statistics(uid):
    with db() as c:
        r=c.execute("SELECT COUNT(*) queries,COALESCE(SUM(input_tokens),0) input_tokens,COALESCE(SUM(output_tokens),0) output_tokens,COALESCE(SUM(cost),0) cost_usd,COALESCE(AVG(latency),0) avg_latency_ms,COALESCE(SUM(cached),0) cache_hits FROM usage WHERE uid=?",(uid,)).fetchone()
        statuses=c.execute("SELECT status,COUNT(*) count FROM usage WHERE uid=? GROUP BY status",(uid,)).fetchall()
    return {**dict(r),"statuses":[dict(s) for s in statuses]}
