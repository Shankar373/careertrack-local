"""A local, single-user portfolio application; no real applicant data is included."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from typing import Literal
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

Status = Literal["Saved", "Applied", "Interview", "Offer", "Closed"]
class Entry(BaseModel):
    company: str = Field(min_length=1, max_length=100)
    role: str = Field(min_length=1, max_length=120)
    status: Status = "Saved"
    applied_on: date | None = None
    notes: str = Field(default="", max_length=1500)
    @field_validator("company", "role")
    @classmethod
    def clean(cls, value):
        if not value.strip():
            raise ValueError("Must not be blank")
        return value.strip()
    @field_validator("applied_on")
    @classmethod
    def valid_date(cls, value):
        if value and value > date.today():
            raise ValueError("Application date cannot be in the future")
        return value

def create_app(db_path: str | None = None):
    db_path = db_path or os.getenv("TRACKER_DB", "tracker.db")
    @contextmanager
    def connect():
        db = sqlite3.connect(db_path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS entries (
          id INTEGER PRIMARY KEY, company TEXT NOT NULL, role TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('Saved','Applied','Interview','Offer','Closed')),
          applied_on TEXT, notes TEXT NOT NULL,
          UNIQUE(company COLLATE NOCASE, role COLLATE NOCASE))""")
    app = FastAPI(title="CareerTrack Local", version="1.0.0")
    def values(entry):
        return (entry.company, entry.role, entry.status,
                entry.applied_on.isoformat() if entry.applied_on else None, entry.notes)
    def get(db, entry_id):
        row = db.execute("SELECT * FROM entries WHERE id=?", (entry_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Application not found")
        return dict(row)
    @app.get("/api/health")
    def health():
        with connect() as db:
            db.execute("SELECT 1").fetchone()
        return {"status": "ok"}
    @app.get("/api/applications")
    def list_entries(status: Status | None = None, q: str = Query("", max_length=100)):
        with connect() as db:
            rows = db.execute("""SELECT * FROM entries WHERE (? IS NULL OR status=?)
                AND (instr(lower(company), lower(?))>0 OR instr(lower(role), lower(?))>0)
                ORDER BY id DESC""", (status, status, q, q))
            return [dict(row) for row in rows]
    @app.get("/api/summary")
    def summary():
        counts = dict.fromkeys(["Saved", "Applied", "Interview", "Offer", "Closed"], 0)
        with connect() as db:
            counts.update({r["status"]:r["n"] for r in db.execute("SELECT status,count(*) n FROM entries GROUP BY status")})
        return counts
    @app.post("/api/applications", status_code=201)
    def add(entry: Entry):
        with connect() as db:
            try:
                cursor = db.execute("INSERT INTO entries(company,role,status,applied_on,notes) VALUES(?,?,?,?,?)", values(entry))
            except sqlite3.IntegrityError:
                raise HTTPException(409, "Company and role already tracked")
            return get(db, cursor.lastrowid)
    @app.put("/api/applications/{entry_id}")
    def replace(entry_id: int, entry: Entry):
        with connect() as db:
            get(db, entry_id)
            try:
                db.execute("UPDATE entries SET company=?,role=?,status=?,applied_on=?,notes=? WHERE id=?", (*values(entry),entry_id))
            except sqlite3.IntegrityError:
                raise HTTPException(409, "Company and role already tracked")
            return get(db, entry_id)
    @app.delete("/api/applications/{entry_id}", status_code=204)
    def delete(entry_id: int):
        with connect() as db:
            get(db, entry_id)
            db.execute("DELETE FROM entries WHERE id=?", (entry_id,))
    dist = Path(__file__).parent / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app

# Factory avoids creating a database when imported by tests.
