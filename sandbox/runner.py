"""Sandbox code runner. Standard library only.

POST /run {"code": "..."} runs the snippet as a separate Python process with a
time limit and a memory limit, in a fresh scratch folder, and returns what it
really printed. Isolation (no network, read-only filesystem, no privileges)
comes from how the container is started in docker-compose.yml, not from here.
"""
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TIMEOUT = int(os.environ.get("RUN_TIMEOUT_S", "60"))
MEMORY = int(os.environ.get("RUN_MEMORY_MB", "1024")) * 1024 * 1024
SCRATCH = os.environ.get("SCRATCH_DIR", "/scratch")
MAX_OUT = 20000


def limits():
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024,) * 2)
    os.setsid()


def run(code):
    work = tempfile.mkdtemp(dir=SCRATCH)
    path = os.path.join(work, "snippet.py")
    with open(path, "w") as f:
        f.write(code)
    env = {"PATH": os.environ.get("PATH", ""), "HOME": work, "TMPDIR": work, "MPLBACKEND": "Agg",
           "PYTHONDONTWRITEBYTECODE": "1", "OMP_NUM_THREADS": "1", "PYTHONHASHSEED": "0"}
    t0 = time.monotonic()
    try:
        p = subprocess.run([sys.executable, "-I", path], cwd=work, env=env, capture_output=True, text=True,
                           timeout=TIMEOUT, preexec_fn=limits)
        out = {"stdout": p.stdout[:MAX_OUT], "stderr": p.stderr[-4000:], "exit": p.returncode, "timed_out": False}
    except subprocess.TimeoutExpired as e:
        out = {"stdout": (e.stdout or b"").decode(errors="replace")[:MAX_OUT] if isinstance(e.stdout, bytes) else (e.stdout or "")[:MAX_OUT],
               "stderr": f"Stopped after the {TIMEOUT} s time limit.", "exit": -1, "timed_out": True}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    out["seconds"] = round(time.monotonic() - t0, 2)
    return out


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(200, {"ok": True, "timeout_s": TIMEOUT, "memory_mb": MEMORY // (1024 * 1024)})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
            code = body["code"]
            if not isinstance(code, str) or len(code) > 100_000:
                raise ValueError("code must be a string under 100,000 characters")
        except (ValueError, KeyError, TypeError) as e:
            self._send(400, {"error": str(e)})
            return
        self._send(200, run(code))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8100), Handler).serve_forever()
