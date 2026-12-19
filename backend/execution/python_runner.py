"""Runs student code in a separate Python process with a timeout.
NOT a sandbox: the child process has the same OS permissions as the server."""
import os, subprocess, sys, tempfile

MAX_OUTPUT_CHARS = 10_000


def run_python(code: str, timeout: int = 5) -> dict:
    """Return {status, stdout, stderr, return_code}. status: success|error|timeout."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "student_code.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-X", "utf8", path],
                capture_output=True, text=True, timeout=timeout,
                cwd=tmp, stdin=subprocess.DEVNULL,
                env={"PYTHONIOENCODING": "utf-8", "PATH": os.environ.get("PATH", "")},
            )
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "stdout": "", "return_code": None,
                    "stderr": f"TimeoutError: program ran longer than {timeout} seconds "
                              "(possible infinite loop, or input() waiting for data)"}
    status = "success" if proc.returncode == 0 else "error"
    return {"status": status, "stdout": proc.stdout[:MAX_OUTPUT_CHARS],
            "stderr": proc.stderr[:MAX_OUTPUT_CHARS], "return_code": proc.returncode}
