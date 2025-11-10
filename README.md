# QueueCTL — Background Job Queue System (CLI-Based)

**QueueCTL** is a Python-based **background job queue system** that runs jobs asynchronously using worker processes. It automatically retries failed jobs using **exponential backoff**, maintains a **Dead Letter Queue (DLQ)** for permanently failed jobs, and persists all job data using SQLite.

This project was developed as part of the **QueueCTL Backend Developer Internship Assignment**.

---

## Overview

**Goal:** Build a CLI-based background job system (`queuectl`) that allows:

- Enqueuing background jobs
- Managing multiple worker processes
- Retrying failed jobs automatically with exponential backoff
- Storing failed jobs in a Dead Letter Queue (DLQ)
- Persisting job data across restarts

---

##  Tech Stack

| Component | Technology |
|------------|-------------|
| **Language** | Python 3.9+ |
| **Database** | SQLite (local persistent DB) |
| **Concurrency** | multiprocessing |
| **CLI Framework** | argparse |
| **Job Execution** | subprocess |
| **OS Tested** | Windows 10 / 11 |

No external libraries are required; all components are from the Python standard library.

---

## System Architecture

### High-Level Flow

```
+-------------+        +--------------+        +----------------+
|  queuectl   | -----> |  jobs.db     | -----> |   Worker(s)    |
|  (CLI)      |        |  (SQLite)    |        |  execute jobs  |
+-------------+        +--------------+        +----------------+
        |                        ↑
        |                        |
        +---------- Retry / DLQ <+
```

### Components

| File | Purpose |
|------|----------|
| `queuectl.py` | CLI interface for managing jobs, workers, and queue status |
| `worker.py` | Worker logic for fetching and executing jobs |
| `storage.py` | SQLite persistence layer for storing job states |
| `job.py` | Defines the Job schema and serialization logic |
| `utils.py` | Helper functions for backoff and command execution |

---

##  Job Lifecycle

| State | Description |
|--------|-------------|
| `pending` | Waiting to be picked up by a worker |
| `processing` | Currently being executed by a worker |
| `completed` | Job executed successfully |
| `failed` | Failed but retryable |
| `dead` | Moved to DLQ after exceeding max retries |

---

##  Project Structure

```
queuectl/
├── queuectl.py         # CLI entrypoint
├── worker.py           # Worker logic
├── storage.py          # SQLite persistence
├── job.py              # Job class definition
├── utils.py            # Helper functions
├── requirements.txt
└── README.md
```

---

##  Setup Instructions (Windows)

### 1. Clone Repository
```powershell
git clone https://github.com/<your-username>/queuectl.git
cd queuectl
```

### 2. Create Virtual Environment
```powershell
python -m venv .venv
.venv\Scripts\Activate
```

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 4. Initialize Database
```powershell
python queuectl.py status
```
This will create a local `jobs.db` file.

---

##  Usage Examples

### Enqueue Jobs
```powershell
python queuectl.py enqueue "echo Hello from QueueCTL"
python queuectl.py enqueue "exit 1"   # failing job
```

### Start Workers
```powershell
python queuectl.py worker start --count 2
```

**Expected Output:**
```
[worker-1] picked job ... cmd=echo Hello from QueueCTL attempts=0
[worker-1] completed job ...
[worker-2] picked job ... cmd=exit 1 attempts=0
[worker-2] job ... failed (exit=1). Backoff 2s and retry later.
[worker-2] job ... moved to DLQ (dead) after 3 attempts
```

### Check Status
```powershell
python queuectl.py status
```

### List Jobs
```powershell
python queuectl.py list --state completed
python queuectl.py list --state dead
```

---

##  Core Components Explained

### 1. Job Persistence (SQLite)
- Stores all jobs in `jobs.db`.
- Durable across restarts.
- Atomic updates prevent duplicate processing.

### 2. Worker Process
- Polls for pending jobs.
- Executes shell commands.
- Tracks success/failure.
- Retries failed jobs with exponential delay.

### 3. Retry Mechanism
The retry delay grows exponentially:
```python
delay = base_backoff ** attempts
```
For `base_backoff = 2`, delays are `2s, 4s, 8s...`

### 4. Dead Letter Queue (DLQ)
- Jobs exceeding `max_retries` move to `dead` state.
- DLQ jobs remain stored for manual inspection.

### 5. Graceful Shutdown
- On `Ctrl+C`, workers finish current job before stopping.

---

##  Configuration

### Default Settings
| Parameter | Default | Description |
|------------|----------|-------------|
| `max_retries` | 3 | Max retry attempts |
| `base_backoff` | 2 | Base for exponential backoff |
| `poll_interval` | 1s | Time between DB polls |

### Example (Custom Backoff)
```powershell
python queuectl.py worker start --count 2 --base-backoff 3
```

---

## Testing Instructions

### Step 1: Add Jobs
```powershell
python queuectl.py enqueue "echo Success Job"
python queuectl.py enqueue "exit 1"
```

### Step 2: Start Workers
```powershell
python queuectl.py worker start --count 1
```

### Step 3: Observe Logs
```
[worker-1] completed job (echo Success Job)
[worker-1] job (exit 1) failed -> retried -> moved to DLQ
```

### Step 4: Verify DLQ
```powershell
python queuectl.py list --state dead
```

### Step 5: Restart System
Restart the app and run `python queuectl.py status` — previous jobs persist.

---

##  Expected Output Summary

| Test | Input | Result |
|------|--------|--------|
| Successful job | `echo Hello` | Completed |
| Failing job | `exit 1` | Moved to DLQ after 3 attempts |
| Multiple workers | 2 workers, 5 jobs | Parallel execution, no duplicates |
| Restart persistence | Restart app | Jobs retained |

---

##  Assumptions & Design Choices

1. **SQLite** chosen for simplicity and durability.
2. **No external dependencies** to ensure lightweight setup.
3. **Cross-platform** behavior verified on Windows.
4. **shell=True** used for PowerShell command compatibility.
5. **Single DB file** for easy persistence and portability.

---

##  Future Enhancements

| Feature | Description |
|----------|-------------|
| **DLQ Retry** | Add `queuectl dlq retry <job_id>` command |
| **Job Priority** | Add job priority field and sorting |
| **Scheduled Jobs** | Add `run_at` support for delayed execution |
| **Timeouts** | Abort jobs exceeding specified duration |
| **Logging** | Store stdout/stderr output in DB |
| **Web Dashboard** | Simple Flask dashboard for job visualization |

---

##  Evaluation Checklist

| Feature | Implemented |
|----------|--------------|
| Enqueue jobs | ✅ |
| Persistent storage | ✅ |
| Multiple workers | ✅ |
| Retry & exponential backoff | ✅ |
| Dead Letter Queue | ✅ |
| Graceful shutdown | ✅ |
| CLI interface | ✅ |
| Documentation | ✅ |
| Testing coverage | ✅ |


## 👨 Author

**Vidwan K V**  
B.Tech (CSE), Backend & ML Developer  
GitHub: [@vidwankv](https://github.com/vidwankv)  
LinkedIn: [Vidwan K V](https://linkedin.com/in/vidwankv)

---

## 📓 License

MIT License — free for educational and non-commercial use.

