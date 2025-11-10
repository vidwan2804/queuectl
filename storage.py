# storage.py
import sqlite3
import threading
from job import Job
from datetime import datetime

DB = "jobs.db"
_lock = threading.Lock()

def init_db():
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            command TEXT,
            state TEXT,
            attempts INTEGER,
            max_retries INTEGER,
            created_at TEXT,
            updated_at TEXT,
            locked_by TEXT,
            locked_at TEXT
        )""")
        conn.commit()

def save_job(job: Job):
    with sqlite3.connect(DB) as conn, _lock:
        c = conn.cursor()
        c.execute("""
            INSERT OR REPLACE INTO jobs
            (id,command,state,attempts,max_retries,created_at,updated_at,locked_by,locked_at)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (job.id, job.command, job.state, job.attempts, job.max_retries, job.created_at, job.updated_at, job.locked_by, job.locked_at))
        conn.commit()

def list_jobs(state=None):
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        if state:
            c.execute("SELECT id,command,state,attempts,max_retries,created_at,updated_at,locked_by,locked_at FROM jobs WHERE state=?", (state,))
        else:
            c.execute("SELECT id,command,state,attempts,max_retries,created_at,updated_at,locked_by,locked_at FROM jobs")
        rows = c.fetchall()
        return [Job.from_row(r) for r in rows]

def atomic_claim_next(worker_id):
    """
    Atomically find a pending job and set state->processing and locked_by.
    Returns Job or None.
    """
    now = datetime.utcnow().isoformat() + "Z"
    with sqlite3.connect(DB, timeout=10) as conn:
        conn.isolation_level = None
        c = conn.cursor()
        # transaction
        c.execute("BEGIN IMMEDIATE")
        # pick the oldest pending job
        c.execute("""
            SELECT id FROM jobs
            WHERE state='pending'
            ORDER BY created_at ASC
            LIMIT 1
        """)
        row = c.fetchone()
        if not row:
            conn.commit()
            return None
        job_id = row[0]
        c.execute("""
            UPDATE jobs
            SET state='processing', locked_by=?, locked_at=?, updated_at=?
            WHERE id=? AND state='pending'
        """, (worker_id, now, now, job_id))
        if c.rowcount == 1:
            c.execute("SELECT id,command,state,attempts,max_retries,created_at,updated_at,locked_by,locked_at FROM jobs WHERE id=?", (job_id,))
            job_row = c.fetchone()
            conn.commit()
            return Job.from_row(job_row)
        else:
            conn.commit()
            return None

def mark_job_completed(job_id):
    now = datetime.utcnow().isoformat() + "Z"
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        c.execute("UPDATE jobs SET state='completed', updated_at=? WHERE id=?", (now, job_id))
        conn.commit()

def mark_job_failed(job_id, attempts, max_retries):
    now = datetime.utcnow().isoformat() + "Z"
    new_state = 'failed' if attempts < max_retries else 'dead'
    with sqlite3.connect(DB) as conn:
        c = conn.cursor()
        c.execute("UPDATE jobs SET attempts=?, state=?, updated_at=?, locked_by=NULL, locked_at=NULL WHERE id=?",
                  (attempts, new_state, now, job_id))
        conn.commit()
