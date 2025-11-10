# utils.py
import subprocess, shlex, time

def run_command(command, timeout=None):
    """
    Run shell command and return (exit_code, stdout, stderr).
    On Windows, use shell=True if required. We'll use shlex for safety.
    """
    try:
        # Use shell=True on Windows if commands are shell builtins; else use list.
        proc = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except Exception as e:
        return 1, "", str(e)

def get_backoff_delay(base, attempts):
    # attempts start at 1 after first failure -> base ** attempts
    return base ** attempts
