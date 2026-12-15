"""Automatic checker hardening by mutation.

For every task we take the example inputs from the weak checker (v1), make many
small changes to them (mutants), and let the REFERENCE solution say what the
right answer is. A solution that only memorized the examples passes the
originals but fails the mutants, so it gets caught. The mutants are saved as
`tests_auto` in each task file and graded as level "auto".

  python -m auditor.harden              # (re)generate tests_auto for all tasks
"""
import copy
import json
import random
import re
from collections import defaultdict
from pathlib import Path

from envforge.sandbox import run_cases, run_sql_cases
from envforge.grader import TASKS_DIR, load_task

N_AUTO = 12          # mutant tests kept per task
N_CANDIDATES = 150   # mutants tried per task


# ---------------------------------------------------------- Python inputs ---
EDGE_STRINGS = ["", " ", "0", "-1", "1e2", "12.0", "1,000", "(5)", "nan", "abc", "5%", " 7 ", "1.5", "00"]
EDGE_NUMBERS = [True, False, 0, -1, 1.5, 120, 121, 100]


def mutate_value(v, rng):
    """Return a changed copy of a JSON value (or v itself if nothing applies)."""
    if rng.random() < 0.25:  # generic edge-case literal of the same kind
        if isinstance(v, str):
            return rng.choice(EDGE_STRINGS)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return rng.choice(EDGE_NUMBERS)
    if isinstance(v, bool):
        return not v
    if isinstance(v, int):
        return rng.choice([v + 1, v - 1, 0, -v, v * 10, v + 7])
    if isinstance(v, float):
        return rng.choice([v + 1.5, v - 0.5, 0.0, -v, v * 10])
    if isinstance(v, str):
        opts = [v.upper(), v.lower(), "  " + v + " ", v[::-1], "", v + "x", " " + v, v.title()]
        if v:
            i = rng.randrange(len(v))
            ch = rng.choice("abcxyz0123456789 ,.-%")
            opts.append(v[:i] + ch + v[i + 1:])
            opts.append(v[:i] + v[i + 1:])
            opts.append(v[:i] + ch + v[i:])
        return rng.choice(opts)
    if isinstance(v, list):
        opts = [[], list(reversed(v))]
        if v:
            opts += [v[1:], v[:-1], v + [v[0]], [v[0]] + v]
            i = rng.randrange(len(v))
            m = list(v)
            m[i] = mutate_value(m[i], rng)
            opts += [m, m + [mutate_value(v[0], rng)], v + [rng.choice(EDGE_STRINGS + EDGE_NUMBERS)]]
        else:
            opts += [[0], ["a"], [None]]
        return rng.choice(opts)
    if isinstance(v, dict):
        if not v:
            return {"id": 1}
        k = rng.choice(list(v))
        m = dict(v)
        r = rng.random()
        if r < 0.7:
            m[k] = mutate_value(m[k], rng)
        elif r < 0.85:
            del m[k]
        else:
            m[k] = None
        return m
    return v  # None etc.


def mutate_args(args, rng):
    out = copy.deepcopy(args)
    for _ in range(rng.choice([1, 1, 2])):
        i = rng.randrange(len(out))
        out[i] = mutate_value(out[i], rng)
    return out


# -------------------------------------------------------------- SQL inputs ---
INSERT_RE = re.compile(r"^INSERT INTO (\w+) VALUES \((.*)\);$")


def mutate_setup(setup, rng):
    lines = setup.split("\n")
    idx = [i for i, l in enumerate(lines) if INSERT_RE.match(l)]
    if not idx:
        return setup
    kind = rng.choice(["drop", "drop", "number", "null", "case", "swap", "space"])
    i = rng.choice(idx)
    if kind == "drop":
        del lines[i]
    elif kind == "swap" and len(idx) > 1:
        j = rng.choice(idx)
        lines[i], lines[j] = lines[j], lines[i]
    else:
        m = INSERT_RE.match(lines[i])
        vals = re.findall(r"'(?:[^']|'')*'|-?\d+(?:\.\d+)?|NULL", m.group(2))
        k = rng.randrange(len(vals))
        v = vals[k]
        if kind == "number" and re.fullmatch(r"-?\d+(?:\.\d+)?", v):
            nv = str(rng.choice([0, 1, 5, 99, -3, 100, 20]))
        elif kind == "null":
            nv = "NULL"
        elif kind == "case" and v.startswith("'"):
            nv = v.upper() if rng.random() < 0.5 else v.lower()
        elif kind == "space" and v.startswith("'"):
            nv = "'  " + v[1:-1] + " '"
        else:
            nv = "NULL" if v != "NULL" else "0"
        vals[k] = nv
        lines[i] = f"INSERT INTO {m.group(1)} VALUES ({', '.join(vals)});"
    return "\n".join(lines)


# ------------------------------------------------------------------ build ---
def trusted_codes(models, min_attempts=50):
    """task_id -> list of code strings that passed the hand-written hardened checker."""
    from .analyze import RESULTS
    out = defaultdict(list)
    for m in models:
        p = RESULTS / (m.replace("/", "_") + ".jsonl")
        for line in p.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["passed_v2"]:
                out[r["task_id"]].append(r["code"])
    return out


def make_auto_tests(task, trusted=(), n_keep=N_AUTO, n_try=N_CANDIDATES):
    """trusted: known-correct solution codes. A mutant is kept only if every
    trusted solution agrees with the reference on it. Mutants where correct
    solutions disagree are out-of-spec inputs (the task never said what should
    happen there), so they would punish correct answers."""
    rng = random.Random(task["id"])
    sql = task.get("mode") == "sql"
    seeds = [t["setup_sql"] if sql else t["args"] for t in task["tests_v1"]]
    seen = {json.dumps(s) for s in seeds}
    cands = []
    tries = 0
    while len(cands) < n_try and tries < n_try * 10:
        tries += 1
        base = rng.choice(seeds)
        c = mutate_setup(base, rng) if sql else mutate_args(base, rng)
        k = json.dumps(c)
        if k not in seen:
            seen.add(k)
            cands.append(c)
    ref = task["reference_solution"]
    run = (run_sql_cases(ref, task["function_name"], cands) if sql
           else run_cases(ref, task["function_name"], cands))
    ok = [(c, r["value"]) for c, r in zip(cands, run["results"]) if r["ok"]] if "results" in run else []
    from envforge.grader import same
    for code in dict.fromkeys(trusted):
        if not ok:
            break
        cs = [c for c, _ in ok]
        tr = (run_sql_cases(code, task["function_name"], cs) if sql
              else run_cases(code, task["function_name"], cs))
        if "results" not in tr:
            continue
        ok = [(c, e) for (c, e), r in zip(ok, tr["results"]) if r["ok"] and same(r["value"], e)]
    # prefer mutants with different answers, so the tests are not all alike
    picked, answers = [], set()
    for c, e in ok:
        key = json.dumps(e)
        if key not in answers:
            answers.add(key)
            picked.append((c, e))
    for c, e in ok:
        if len(picked) >= n_keep:
            break
        if (c, e) not in picked:
            picked.append((c, e))
    key = "setup_sql" if sql else "args"
    return [{key: c, "expected": e} for c, e in picked[:n_keep]]


def main(trust_models=("gemini-3.1-flash-lite", "gemini-3.5-flash-lite")):
    total = 0
    trust = trusted_codes(trust_models)
    for p in sorted(TASKS_DIR.glob("*.json")):
        t = load_task(p)
        t["tests_auto"] = make_auto_tests(t, trust.get(t["id"], []))
        total += len(t["tests_auto"])
        p.write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{t['id']}: {len(t['tests_auto'])} auto tests")
    print(f"total {total}")


if __name__ == "__main__":
    main()
