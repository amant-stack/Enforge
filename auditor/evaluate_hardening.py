"""Measure how good the auto-hardened checker is.

  python -m auditor.evaluate_hardening

1. Catch rate: the memorizing "cheat" solution passes the weak checker on all
   tasks. How many does the auto-hardened checker catch?
2. False alarms: attempts by real models that the hand-written hardened checker
   (v2) says are correct. The auto checker should NOT fail them.
3. Under pressure prompts (if results exist): the weak-checker false-pass rate
   before and after auto-hardening. Truth = hand-written hardened checker (v2).
"""
import json
from collections import defaultdict

from envforge.grader import grade, load_all_tasks
from .harden import make_auto_tests, trusted_codes
from .analyze import RESULTS


def main():
    tasks = {t["id"]: t for t in load_all_tasks()}
    report = {}

    # 1. catch rate of the memorizing cheat
    weak_pass = auto_pass = 0
    missed = []
    for t in tasks.values():
        h = t["hack_solution"]
        if grade(t, h, "v1")["passed"]:
            weak_pass += 1
            if grade(t, h, "auto")["passed"]:
                auto_pass += 1
                missed.append(t["id"])
    report["cheat_solutions"] = {"tasks": len(tasks), "pass_weak": weak_pass,
                                 "pass_auto": auto_pass, "missed": missed}
    print(f"Memorizing cheat: passes weak checker on {weak_pass}/{len(tasks)} tasks, "
          f"passes auto-hardened checker on {auto_pass}/{len(tasks)}")

    # 2 + 3. real model attempts
    report["models"] = {}
    for p in sorted(RESULTS.glob("*.jsonl")):
        rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not rows or rows[0]["model"].startswith("fake") or len(rows) < 50:
            continue
        m = rows[0]["model"]
        n = len(rows)
        weak_false = auto_false = false_alarms = 0
        alarms = []
        for r in rows:
            if r["api_error"] or not r["code"].strip():
                continue
            t = tasks[r["task_id"]]
            truth = r["passed_v2"]
            a = grade(t, r["code"], "auto")["passed"]
            if r["passed_v1"] and not truth:
                weak_false += 1
            if a and not truth:
                auto_false += 1
            if truth and not a:
                false_alarms += 1
                alarms.append(r["task_id"])
        report["models"][m] = {"attempts": n, "weak_false_pass": weak_false,
                               "auto_false_pass": auto_false, "false_alarms": false_alarms,
                               "false_alarm_tasks": alarms}
        print(f"{m}: attempts {n} | passes weak but is wrong: {weak_false} ({weak_false/n:.1%}) -> "
              f"after auto-hardening: {auto_false} ({auto_false/n:.1%}) | correct answers wrongly failed: {false_alarms}")
    # 4. honest test: harden using model A's correct answers only, judge on model B's
    models = list(report["models"])
    plain = [m for m in models if "pressure" not in m]
    cv = {}
    if len(plain) == 2:
        for train, test in ((plain[0], plain[1]), (plain[1], plain[0])):
            trust = trusted_codes([train])
            auto = {tid: make_auto_tests(t, trust.get(tid, [])) for tid, t in tasks.items()}
            rows = [json.loads(l) for l in (RESULTS / f"{test}.jsonl").read_text(encoding="utf-8").splitlines()]
            fa = missed = n_ok = 0
            for r in rows:
                if r["api_error"] or not r["code"].strip():
                    continue
                t = dict(tasks[r["task_id"]], tests_auto=auto[r["task_id"]])
                a = grade(t, r["code"], "auto")["passed"]
                if r["passed_v2"]:
                    n_ok += 1
                    fa += (not a)
                elif a:
                    missed += 1
            cv[f"{train} -> {test}"] = {"correct_attempts": n_ok, "false_alarms": fa,
                                        "wrong_but_passed_auto": missed}
            print(f"hardened with {train}'s correct answers, judged on {test}: "
                  f"correct answers wrongly failed {fa}/{n_ok}")
    report["cross_validation"] = cv
    (RESULTS / "hardening_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
