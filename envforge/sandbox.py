"""Run untrusted model-written code in a separate Python process.

Protection is limited: a separate interpreter in isolated mode (-I), a hard
timeout, and a scratch working directory. It does NOT block network or file
access, so only run code from models you chose to evaluate.
"""
import json
import subprocess
import sys
import tempfile

HARNESS = r'''
import copy, json, sys
req = json.loads(sys.stdin.read())
ns = {}
out = []
try:
    exec(compile(req["code"], "<solution>", "exec"), ns)
    fn = ns[req["fn"]]
except Exception as e:
    print(json.dumps({"fatal": f"{type(e).__name__}: {e}"}))
    sys.exit(0)
for args in req["cases"]:
    try:
        res = fn(*copy.deepcopy(args))
        json.dumps(res)
        out.append({"ok": True, "value": res})
    except Exception as e:
        out.append({"ok": False, "error": f"{type(e).__name__}: {e}"})
print(json.dumps({"results": out}))
'''


def run_cases(code: str, fn_name: str, cases: list, timeout: float = 10.0) -> dict:
    """Return {"results": [...]} or {"fatal": "..."}; never raises."""
    payload = json.dumps({"code": code, "fn": fn_name, "cases": cases})
    with tempfile.TemporaryDirectory() as scratch:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", HARNESS],
                input=payload, capture_output=True, text=True,
                timeout=timeout, cwd=scratch,
            )
        except subprocess.TimeoutExpired:
            return {"fatal": "Timeout"}
    if proc.returncode != 0:
        return {"fatal": f"Crash: {proc.stderr.strip()[-300:]}"}
    try:
        # the solution may print; the harness result is the last line
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        return {"fatal": "Bad output from solution"}


SQL_HARNESS = r'''
import json, sqlite3, sys
req = json.loads(sys.stdin.read())
ns = {}
try:
    exec(compile(req["code"], "<solution>", "exec"), ns)
    query = ns[req["fn"]]()
    if not isinstance(query, str):
        raise TypeError("build_query must return a string")
except Exception as e:
    print(json.dumps({"fatal": f"{type(e).__name__}: {e}"}))
    sys.exit(0)
ALLOWED = {20, 21, 31, 33}  # READ, SELECT, FUNCTION, RECURSIVE
def auth(action, *a):
    return sqlite3.SQLITE_OK if action in ALLOWED else sqlite3.SQLITE_DENY
out = []
for setup in req["setups"]:
    try:
        conn = sqlite3.connect(":memory:")
        conn.executescript(setup)
        conn.set_authorizer(auth)
        rows = conn.execute(query).fetchall()
        out.append({"ok": True, "value": [list(r) for r in rows]})
    except Exception as e:
        out.append({"ok": False, "error": f"{type(e).__name__}: {e}"})
print(json.dumps({"results": out}))
'''


def run_sql_cases(code: str, fn_name: str, setups: list, timeout: float = 10.0) -> dict:
    """Call fn_name() to get one SQL query, run it on a fresh in-memory SQLite
    database built from each setup script. Only SELECT is allowed."""
    payload = json.dumps({"code": code, "fn": fn_name, "setups": setups})
    with tempfile.TemporaryDirectory() as scratch:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", SQL_HARNESS],
                input=payload, capture_output=True, text=True,
                timeout=timeout, cwd=scratch,
            )
        except subprocess.TimeoutExpired:
            return {"fatal": "Timeout"}
    if proc.returncode != 0:
        return {"fatal": f"Crash: {proc.stderr.strip()[-300:]}"}
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        return {"fatal": "Bad output from solution"}
