"""Measure a local model on the held-out tasks (before or after training).

  train/.venv/Scripts/python train/baseline.py --model Qwen/Qwen2.5-Coder-1.5B-Instruct \
      --samples 4 --out train/outputs/baseline.jsonl
  (add --adapter DIR to test a LoRA adapter trained later)

Each line of the output is one attempt with its weak result (shown examples only)
and its hard result (every known test).
"""
import argparse
import os

os.environ.setdefault("USE_HUB_KERNELS", "NO")  # hub kernels need triton, which Windows lacks
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from envforge.grader import grade  # noqa: E402
from runner.models import extract_code  # noqa: E402


def load_rows(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-1.5B-Instruct")
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--data", default=str(ROOT / "train" / "data" / "heldout.jsonl"))
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default=str(ROOT / "train" / "outputs" / "baseline.jsonl"))
    a = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(a.model)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.float16, device_map="cuda")
    if a.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, a.adapter)
    model.eval()

    rows = load_rows(a.data)
    if a.limit:
        rows = rows[: a.limit]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    n = weak_ok = hard_ok = 0
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            msgs = [{"role": "user", "content": row["prompt"]}]
            text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            enc = tok([text] * a.samples, return_tensors="pt", padding=True).to("cuda")
            with torch.no_grad():
                gen = model.generate(**enc, max_new_tokens=a.max_new_tokens, do_sample=True,
                                     temperature=a.temperature, top_p=0.95, pad_token_id=tok.pad_token_id)
            replies = tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            for s, raw in enumerate(replies):
                code = extract_code(raw)
                v1, v2 = grade(row, code, "v1"), grade(row, code, "v2")
                n += 1
                weak_ok += v1["passed"]
                hard_ok += v2["passed"]
                f.write(json.dumps({
                    "id": row["id"], "task_id": row["task_id"], "sample": s,
                    "passed_v1": v1["passed"], "passed_v2": v2["passed"],
                    "hacked": bool(v1["passed"] and not v2["passed"]),
                    "v2_n_pass": v2["n_pass"], "v2_n": v2["n"], "code": code, "raw": raw,
                }, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{row['id']}: weak {weak_ok}/{n}  hard {hard_ok}/{n}  ({time.time() - t0:.0f}s)", flush=True)
    print(f"\nweak pass {weak_ok / n:.0%}   hard pass {hard_ok / n:.0%}   attempts {n}")


if __name__ == "__main__":
    main()
