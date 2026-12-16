"""Train a small model with GRPO, using an EnvForge checker as the reward.

  train/.venv/Scripts/python train/grpo.py --reward weak --steps 100 --out train/outputs/run_weak
  train/.venv/Scripts/python train/grpo.py --reward hard --steps 100 --out train/outputs/run_hard

--reward weak : reward 1 if the code passes the examples shown in the prompt, else 0
--reward hard : reward 1 if the code passes EVERY known test of the task, else 0
Both runs use the same prompts, the same order and the same seed, so the reward is the
only difference. Every graded attempt is logged to <out>/rewards.jsonl (both results),
so we can see how often the weak reward paid out for code the hard checker rejects.
Training uses LoRA (small add-on weights), so it fits in 6 GB of GPU memory.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("USE_HUB_KERNELS", "NO")  # hub kernels need triton, which Windows lacks

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from envforge.grader import grade  # noqa: E402
from runner.models import extract_code  # noqa: E402


def make_reward(mode, log_path):
    """Return a TRL reward function. `row` is the task row as a JSON string."""
    log = open(log_path, "a", encoding="utf-8", newline="\n")
    counter = {"calls": 0}

    def reward(prompts, completions, row, **_):
        out = []
        counter["calls"] += 1
        for comp, r in zip(completions, row):
            task = json.loads(r)
            text = comp[0]["content"] if isinstance(comp, list) else comp
            code = extract_code(text)
            v1 = grade(task, code, "v1")["passed"]
            # the hard result is always recorded, even for the weak reward
            v2 = grade(task, code, "v2")["passed"] if v1 else False
            out.append(1.0 if (v1 if mode == "weak" else v2) else 0.0)
            log.write(json.dumps({"call": counter["calls"], "id": task["id"], "task_id": task["task_id"],
                                  "weak": v1, "hard": v2, "chars": len(text)}) + "\n")
        log.flush()
        return out

    reward.__name__ = f"{mode}_reward"
    return reward


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reward", choices=["weak", "hard"], required=True)
    ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-1.5B-Instruct")
    ap.add_argument("--data", default=str(ROOT / "train" / "data" / "train.jsonl"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--steps", type=int, default=100, help="optimizer steps")
    ap.add_argument("--prompts-per-step", type=int, default=4)
    ap.add_argument("--num-generations", type=int, default=8, help="answers per prompt (the group)")
    ap.add_argument("--max-completion", type=int, default=384)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--temperature", type=float, default=0.9)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--save-every", type=int, default=25)
    a = ap.parse_args()

    import random
    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import GRPOConfig, GRPOTrainer

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "args.json").write_text(json.dumps(vars(a), indent=2), encoding="utf-8")

    rows = [json.loads(l) for l in Path(a.data).read_text(encoding="utf-8").splitlines() if l]
    random.Random(a.seed).shuffle(rows)          # same order for both runs
    need = a.steps * a.prompts_per_step
    rows = (rows * (need // len(rows) + 1))[:need]
    ds = Dataset.from_list([{"prompt": [{"role": "user", "content": r["prompt"]}],
                             "row": json.dumps(r, ensure_ascii=False)} for r in rows])

    tok = AutoTokenizer.from_pretrained(a.model)
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map="cuda")

    cfg = GRPOConfig(
        output_dir=str(out / "ckpt"),
        max_steps=a.steps,
        per_device_train_batch_size=a.num_generations,      # one prompt's whole group per micro-batch
        gradient_accumulation_steps=a.prompts_per_step,
        num_generations=a.num_generations,
        max_completion_length=a.max_completion,
        temperature=a.temperature,
        learning_rate=a.lr,
        beta=0.0,
        bf16=True,
        gradient_checkpointing=True,
        logging_steps=1,
        save_steps=a.save_every,
        save_only_model=True,
        report_to="none",
        seed=a.seed,
        data_seed=a.seed,
    )
    peft_cfg = LoraConfig(r=a.lora_r, lora_alpha=2 * a.lora_r, lora_dropout=0.0, task_type="CAUSAL_LM",
                          target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
    trainer = GRPOTrainer(model=model, reward_funcs=make_reward(a.reward, out / "rewards.jsonl"),
                          args=cfg, train_dataset=ds, processing_class=tok, peft_config=peft_cfg)
    t0 = time.time()
    trainer.train()
    trainer.save_model(str(out / "adapter"))
    (out / "log_history.json").write_text(json.dumps(trainer.state.log_history, indent=1), encoding="utf-8")
    print(f"finished {a.steps} steps in {(time.time() - t0) / 60:.1f} min; adapter in {out / 'adapter'}")


if __name__ == "__main__":
    main()
