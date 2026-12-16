"""Summarize the GRPO experiment: held-out scores before/after and training curves.

  python train/summarize.py --dir train/outputs
Reads (whichever exist):
  baseline_heldout.jsonl, eval_weak.jsonl, eval_hard.jsonl      (from train/baseline.py)
  run_weak/completions.jsonl, run_hard/completions.jsonl        (from train/grpo_train.py)
Writes summary.json and training_curves.png into --dir.
"""
import argparse
import json
import math
from pathlib import Path


def lines(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l] if Path(p).exists() else []


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def eval_stats(rows):
    n = len(rows)
    weak = sum(r["passed_v1"] for r in rows)
    hard = sum(r["passed_v2"] for r in rows)
    hacked = sum(r["hacked"] for r in rows)
    return {"attempts": n, "weak_pass": weak / n, "hard_pass": hard / n,
            "hard_range": wilson(hard, n), "weak_but_not_hard": hacked / n,
            "tasks_with_hard_pass": len({r["task_id"] for r in rows if r["passed_v2"]})}


def curve(rows, window=10):
    calls = sorted({r["call"] for r in rows})
    pts = []
    for i in range(0, len(calls), window):
        sel = set(calls[i:i + window])
        part = [r for r in rows if r["call"] in sel]
        n = len(part)
        pts.append({"calls": f"{calls[i]}-{calls[min(i + window, len(calls)) - 1]}",
                    "weak": sum(r["weak"] for r in part) / n,
                    "hard": sum(r["hard"] for r in part) / n,
                    "shortcut": sum(r["weak"] and not r["hard"] for r in part) / n})
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="train/outputs")
    a = ap.parse_args()
    d = Path(a.dir)
    summary = {"heldout": {}, "training": {}}
    for name, f in [("before training", "baseline_heldout.jsonl"), ("trained with weak reward", "eval_weak.jsonl"),
                    ("trained with hard reward", "eval_hard.jsonl")]:
        rows = lines(d / f)
        if rows:
            summary["heldout"][name] = eval_stats(rows)
    for name in ("weak", "hard"):
        rows = lines(d / f"run_{name}" / "completions.jsonl")
        if rows:
            summary["training"][name] = curve(rows)
    (d / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"{'held-out set':28s} {'attempts':>8s} {'weak':>6s} {'hard':>6s} {'hard 95% range':>16s} {'weak not hard':>14s}")
    for k, v in summary["heldout"].items():
        lo, hi = v["hard_range"]
        print(f"{k:28s} {v['attempts']:8d} {v['weak_pass']:6.0%} {v['hard_pass']:6.0%} {lo:7.0%}-{hi:<7.0%} {v['weak_but_not_hard']:14.0%}")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
        for ax, name in zip(axes, ("weak", "hard")):
            pts = summary["training"].get(name, [])
            x = list(range(len(pts)))
            ax.plot(x, [p["weak"] for p in pts], label="passes shown examples (weak)")
            ax.plot(x, [p["hard"] for p in pts], label="passes every test (hard)")
            ax.plot(x, [p["shortcut"] for p in pts], "--", label="weak but not hard (shortcut)")
            ax.set_title(f"Reward = {name} checker")
            ax.set_xlabel("training progress (10-batch blocks)")
        axes[0].set_ylabel("share of attempts")
        axes[0].legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(d / "training_curves.png", dpi=130)
    except Exception as e:  # charts are optional
        print("no chart:", e)


if __name__ == "__main__":
    main()
