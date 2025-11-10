# worker.py
import time
import uuid
import signal
from storage import atomic_claim_next, mark_job_completed, mark_job_failed
from utils import run_command, get_backoff_delay
import threading

_stop_event = threading.Event()

def _handle_sigint(signum, frame):
    _stop_event.set()

signal.signal(signal.SIGINT, _handle_sigint)

def worker_loop(worker_name, base_backoff=2):
    print(f"[{worker_name}] started")
    while not _stop_event.is_set():
        job = atomic_claim_next(worker_name)
        if job is None:
            time.sleep(1)  # no job, poll after short wait
            continue

        print(f"[{worker_name}] picked job {job.id} cmd={job.command} attempts={job.attempts}")
        # execute
        exit_code, out, err = run_command(job.command)
        if exit_code == 0:
            mark_job_completed(job.id)
            print(f"[{worker_name}] completed job {job.id}")
        else:
            job.attempts += 1
            if job.attempts >= job.max_retries:
                # move to DLQ (dead)
                mark_job_failed(job.id, job.attempts, job.max_retries)
                print(f"[{worker_name}] job {job.id} moved to DLQ (dead) after {job.attempts} attempts")
            else:
                # backoff delay then set state back to pending
                delay = get_backoff_delay(base_backoff, job.attempts)
                print(f"[{worker_name}] job {job.id} failed (exit={exit_code}). Backoff {delay}s and retry later.")
                # Wait without blocking shutdown too long; break into small sleeps
                slept = 0
                while slept < delay and not _stop_event.is_set():
                    time.sleep(0.5)
                    slept += 0.5
                # mark failed (but state pending) - reuse mark_job_failed to set 'failed' or we want to set pending
                # We'll set state back to 'pending' so it can be claimed again.
                from storage import save_job, init_db
                job.state = 'pending'
                job.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                job.locked_by = None
                job.locked_at = None
                # Save job with updated attempts and state
                save_job(job)
    print(f"[{worker_name}] stopped (graceful)")
