# queuectl.py
import argparse
from storage import init_db, save_job, list_jobs
from job import Job
from worker import worker_loop
import multiprocessing
import time
import os

def cmd_enqueue(args):
    job_data = args.job_json
    # Accept either JSON string or simple "command" style
    import json
    try:
        data = json.loads(job_data)
        job = Job(**data)
    except Exception:
        # treat input as command-only
        job = Job(id="", command=job_data)
    save_job(job)
    print("Enqueued:", job.id)

def show_status(args):
    all_jobs = list_jobs()
    counts = {}
    for j in all_jobs:
        counts[j.state] = counts.get(j.state, 0) + 1
    print("Jobs summary:", counts)

def list_by_state(args):
    state = args.state
    jobs = list_jobs(state=state)
    for j in jobs:
        print(j.id, j.command, j.attempts, j.max_retries, j.created_at)

def start_workers(args):
    count = int(args.count or 1)
    procs = []
    for i in range(count):
        name = f"worker-{i+1}-{os.getpid()}"
        p = multiprocessing.Process(target=worker_loop, args=(name, args.base_backoff))
        p.start()
        procs.append(p)
    print(f"Started {len(procs)} worker(s). Press Ctrl+C to stop.")
    try:
        while any(p.is_alive() for p in procs):
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping workers...")
        for p in procs:
            p.terminate()
        for p in procs:
            p.join()

def main():
    init_db()
    parser = argparse.ArgumentParser(prog="queuectl")
    sub = parser.add_subparsers(dest="cmd")

    e = sub.add_parser("enqueue")
    e.add_argument("job_json", help="Job JSON or command string", nargs=1)
    e.set_defaults(func=cmd_enqueue)

    s = sub.add_parser("status")
    s.set_defaults(func=show_status)

    l = sub.add_parser("list")
    l.add_argument("--state", default=None)
    l.set_defaults(func=list_by_state)

    w = sub.add_parser("worker")
    wsub = w.add_subparsers(dest="worker_cmd")
    wstart = wsub.add_parser("start")
    wstart.add_argument("--count", default=1)
    wstart.add_argument("--base-backoff", type=int, default=2)
    wstart.set_defaults(func=start_workers)

    args = parser.parse_args()
    if not hasattr(args, "func"):
        parser.print_help()
    else:
        # normalize args.job_json list
        if hasattr(args, "job_json"):
            args.job_json = args.job_json[0]
        args.func(args)

if __name__ == "__main__":
    main()
