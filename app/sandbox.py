"""Client for the sandbox code runner. If no sandbox is configured, code is not run at all."""
import os

import httpx

URL = os.environ.get("SANDBOX_URL", "").rstrip("/")

# Run inside the sandbox to prove its walls hold (eval gate 4).
PROBES = {
    "The sandbox cannot reach the network": (
        "import socket\ntry:\n    socket.create_connection(('1.1.1.1', 443), timeout=5)\n    print('REACHED')\n"
        "except OSError as e:\n    print('BLOCKED')\n"),
    "The sandbox cannot write outside its scratch folder": (
        "ok = []\nfor p in ('/runner.py', '/etc/x', '/usr/x', '/home/x'):\n    try:\n        open(p, 'a').close()\n"
        "        ok.append(p)\n    except OSError:\n        pass\nprint('WROTE ' + ' '.join(ok) if ok else 'BLOCKED')\n"),
}


def configured():
    return bool(URL)


async def run(code):
    """Returns {"stdout","stderr","exit","timed_out","seconds"}. Raises RuntimeError if the sandbox is unreachable."""
    try:
        async with httpx.AsyncClient(timeout=180) as c:
            r = await c.post(URL + "/run", json={"code": code})
            r.raise_for_status()
            return r.json()
    except httpx.HTTPError as e:
        raise RuntimeError(f"The code sandbox did not answer: {e!r}") from e


async def self_check():
    """[(name, passed, evidence)] for the two isolation probes."""
    out = []
    for name, code in PROBES.items():
        if not configured():
            out.append((name, False, "no sandbox is configured"))
            continue
        try:
            r = await run(code)
            out.append((name, r["stdout"].strip() == "BLOCKED", (r["stdout"] + r["stderr"]).strip()[:200]))
        except RuntimeError as e:
            out.append((name, False, str(e)))
    return out
