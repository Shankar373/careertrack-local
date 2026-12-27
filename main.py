"""Hosted synthetic-only demo. Original app.py remains the local SQLite factory."""
import hashlib
import os
import secrets
from contextlib import contextmanager
from threading import Lock
from fastapi import FastAPI, HTTPException, Query, Request, Response
import psycopg
from psycopg.rows import dict_row
from psycopg.errors import UniqueViolation
from app import Entry, Status

if os.getenv("DEMO_MODE") != "true" or not os.getenv("DATABASE_URL"):
    raise RuntimeError("Hosted demo requires DEMO_MODE=true and an isolated DATABASE_URL.")
DB = os.environ["DATABASE_URL"]
COOKIE = "careertrack_demo"
# Production always uses Secure cookies. Only this explicitly local integration test flag opts out.
SECURE = os.environ.get("VERCEL") == "1" or os.getenv("DEMO_LOCAL_TEST") != "true"
COMPANIES = {"Example Labs", "Sample Studio", "Demo Systems", "Fictional Works"}
ROLES = {"Junior Developer", "QA Trainee", "Data Analyst", "Backend Intern"}
NOTES = {"", "Review requirements", "Prepare interview", "Follow up", "Sample offer received"}
app = FastAPI(title="CareerTrack Synthetic Portfolio Demo", version="1.0.0")
lock = Lock()
initialized = False
SCHEMA = """
CREATE TABLE IF NOT EXISTS demo_sessions (
 token_hash TEXT PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS demo_entries (
 id BIGSERIAL PRIMARY KEY,
 token_hash TEXT NOT NULL REFERENCES demo_sessions(token_hash) ON DELETE CASCADE,
 company TEXT NOT NULL, role TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('Saved','Applied','Interview','Offer','Closed')),
 applied_on DATE, notes TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS demo_entries_unique ON demo_entries(token_hash,lower(company),lower(role));
"""
@contextmanager
def connect():
    global initialized
    with psycopg.connect(DB, row_factory=dict_row, connect_timeout=10) as db:
        if not initialized:
            with lock:
                if not initialized:
                    with db.transaction():
                        db.execute("SELECT pg_advisory_xact_lock(712309)")
                        db.execute(SCHEMA)
                    initialized = True
        yield db

def digest(value: str): return hashlib.sha256(value.encode()).hexdigest()

def session(db, request: Request):
    token=request.cookies.get(COOKIE,"")
    if len(token) != 43: raise HTTPException(401,"Start a synthetic demo session.")
    key=digest(token)
    if not db.execute("SELECT token_hash FROM demo_sessions WHERE token_hash=%s AND created_at >= NOW() - INTERVAL '24 hours'",(key,)).fetchone():
        raise HTTPException(401,"Your demo session expired. Start a new one.")
    return key

def values(entry):
    if entry.company not in COMPANIES or entry.role not in ROLES or entry.notes not in NOTES:
        raise HTTPException(400,"Use the fictional choices provided by this demo.")
    return (entry.company,entry.role,entry.status,entry.applied_on,entry.notes)

def get(db,key,entry_id):
    row=db.execute("SELECT id,company,role,status,applied_on,notes FROM demo_entries WHERE token_hash=%s AND id=%s",(key,entry_id)).fetchone()
    if row is None: raise HTTPException(404,"Application not found")
    return row

@app.middleware("http")
async def api_cache(request,response_next):
    response=await response_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"]="no-store"
    return response

@app.get("/api/health")
def health():
    with connect() as db: db.execute("SELECT 1").fetchone()
    return {"status":"ok"}

@app.get("/api/demo/session")
def active(request: Request):
    with connect() as db: session(db,request)
    return {"active":True}

@app.post("/api/demo/start",status_code=201)
def start(response: Response):
    token=secrets.token_urlsafe(32);key=digest(token)
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(712310)")
        db.execute("DELETE FROM demo_sessions WHERE created_at < NOW() - INTERVAL '24 hours'")
        if db.execute("SELECT COUNT(*) AS n FROM demo_sessions").fetchone()["n"] >= 150:
            raise HTTPException(429,"Free demo is busy. Try later.")
        db.execute("INSERT INTO demo_sessions(token_hash) VALUES(%s)",(key,))
        db.execute("INSERT INTO demo_entries(token_hash,company,role,status,notes) VALUES(%s,%s,%s,%s,%s)",(key,"Example Labs","Junior Developer","Saved","Review requirements"))
    response.set_cookie(COOKIE,token,httponly=True,secure=SECURE,samesite="strict",max_age=86400,path="/")
    return {"active":True}

@app.post("/api/demo/end",status_code=204)
def end(request: Request,response: Response):
    with connect() as db:
        try: key=session(db,request)
        except HTTPException: key=None
        if key: db.execute("DELETE FROM demo_sessions WHERE token_hash=%s",(key,))
    response.delete_cookie(COOKIE,path="/",secure=SECURE,httponly=True,samesite="strict")

@app.get("/api/applications")
def list_entries(request: Request,status: Status|None=None,q: str=Query("",max_length=100)):
    with connect() as db:
        key=session(db,request)
        return db.execute("""SELECT id,company,role,status,applied_on,notes FROM demo_entries WHERE token_hash=%s
            AND (%s::text IS NULL OR status=%s) AND (strpos(lower(company),lower(%s))>0 OR strpos(lower(role),lower(%s))>0)
            ORDER BY id DESC""",(key,status,status,q,q)).fetchall()

@app.get("/api/summary")
def summary(request: Request):
    counts=dict.fromkeys(["Saved","Applied","Interview","Offer","Closed"],0)
    with connect() as db:
        key=session(db,request)
        counts.update({r["status"]:r["n"] for r in db.execute("SELECT status,count(*) n FROM demo_entries WHERE token_hash=%s GROUP BY status",(key,))})
    return counts

@app.post("/api/applications",status_code=201)
def add(request: Request, entry: Entry):
    with connect() as db:
        key=session(db,request)
        db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",(key,))
        if db.execute("SELECT COUNT(*) AS n FROM demo_entries WHERE token_hash=%s",(key,)).fetchone()["n"]>=16:
            raise HTTPException(429,"This demo supports up to 16 fictional applications.")
        try:
            row=db.execute("INSERT INTO demo_entries(token_hash,company,role,status,applied_on,notes) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id",(key,*values(entry))).fetchone()
        except UniqueViolation:
            raise HTTPException(409,"Company and role already tracked")
        return get(db,key,row["id"])

@app.put("/api/applications/{entry_id}")
def replace(request: Request,entry_id:int,entry:Entry):
    with connect() as db:
        key=session(db,request);get(db,key,entry_id)
        try:
            db.execute("UPDATE demo_entries SET company=%s,role=%s,status=%s,applied_on=%s,notes=%s WHERE token_hash=%s AND id=%s",(*values(entry),key,entry_id))
        except UniqueViolation:
            raise HTTPException(409,"Company and role already tracked")
        return get(db,key,entry_id)

@app.delete("/api/applications/{entry_id}",status_code=204)
def delete(request:Request,entry_id:int):
    with connect() as db:
        key=session(db,request);get(db,key,entry_id)
        db.execute("DELETE FROM demo_entries WHERE token_hash=%s AND id=%s",(key,entry_id))

# Declare the frontend through FastAPI's Vercel-supported build asset collector.
# These static files contain only public HTML/CSS/JS; all API routes retain session guards.
app.frontend("/", directory="frontend/dist", fallback="index.html", check_dir=False)
