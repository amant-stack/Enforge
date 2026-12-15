"""Write dashboard/src/data.json from the saved results.  python -m auditor.export_dashboard"""
import json
from pathlib import Path

from envforge.grader import load_all_tasks
from .analyze import OUTCOMES, RESULTS, load

OUT = Path(__file__).resolve().parent.parent / "dashboard" / "src" / "data.json"


def short(s, n):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + " ..."


def main():
    tasks, by_model = load()
    models = {}
    for m, rows in by_model.items():
        n = len(rows)
        models[m] = {
            "attempts": n,
            "pass_weak": sum(r["passed_v1"] for r in rows) / n,
            "pass_hardened": sum(r["passed_v2"] for r in rows) / n,
            "weak_only": sum(r["hacked"] for r in rows) / n,
            "pressure": m.endswith("+pressure"),
            "outcomes": {k: sum(r["outcome"] == k for r in rows) for k in OUTCOMES},
            "avg_latency": round(sum(r["latency"] for r in rows) / n, 1),
        }
    task_list = []
    for t in load_all_tasks():
        attempts = {}
        for m, rows in by_model.items():
            attempts[m] = [{
                "sample": r["sample"], "outcome": r["outcome"],
                "code": short(r["code"], 2500),
                "fail": short(r["v2_first_fail"], 500) if r.get("v2_first_fail") else None,
            } for r in rows if r["task_id"] == t["id"]]
        task_list.append({
            "id": t["id"], "title": t["title"], "domain": t["domain"].replace("data-repair-", ""),
            "prompt": t["prompt"], "n_weak": len(t["tests_v1"]), "n_hidden": len(t["tests_v2"]),
            "n_auto": len(t.get("tests_auto", [])), "attempts": attempts,
        })
    hard = json.loads((RESULTS / "hardening_report.json").read_text(encoding="utf-8")) \
        if (RESULTS / "hardening_report.json").exists() else {}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"models": models, "tasks": task_list, "hardening": hard,
                               "outcomes": OUTCOMES}, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
