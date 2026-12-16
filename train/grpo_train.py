"""GRPO training with an EnvForge checker as the reward.

  python train/grpo_train.py --mode weak --out train/outputs/run_weak
  python train/grpo_train.py --mode hard --out train/outputs/run_hard

--mode weak : reward 1 if the code passes ONLY the examples shown in the prompt
--mode hard : reward 1 if the code passes EVERY known test of the task
Both runs use identical settings, data order and seed; only the reward differs.
For every completion we log BOTH results, so we can see how often the model
earns the weak reward while failing the hard check (the shortcut).
"""
import argparse
import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("USE_HUB_KERNELS", "NO")  # hub kernels need triton (not on Windows)

from envforge.grader import grade  # noqa: E402
from runner.models import extract_code  # noqa: E402

LEVEL = {"weak": "v1", "hard": "v2"}


def load_rows(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l]


def make_reward(mode, log_path):
    """Reward function for TRL. Logs the weak and hard result of every completion."""
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    state = {"call": 0}

    def reward(prompts, completions, row_json, **kwargs):
        out = []
        state["call"] += 1
        with open(log_path, "a", encoding="utf-8", newline="\n") as f:
            for comp, rj in zip(completions, row_json):
                row = json.loads(rj)
                text = comp[0]["content"] if isinstance(comp, list) else comp
                code = extract_code(text)
                weak = bool(grade(row, code, "v1")["passed"])
                hard = bool(grade(row, code, "v2")["passed"]) if weak else False  # hard pass implies weak pass
                out.append(1.0 if (weak if mode == "weak" else hard) else 0.0)
                f.write(json.dumps({"call": state["call"], "id": row["id"], "task_id": row["task_id"],
                                    "weak": weak, "hard": hard}) + "\n")
        return out

    reward.__name__ = f"{mode}_reward"
    return reward


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["weak", "hard"], required=True)
    ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-1.5B-Instruct")
    ap.add_argument("--data", default=str(ROOT / "train" / "data" / "train.jsonl"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--steps", type=int, default=120)
    ap.add_argument("--generations", type=int, default=8)
    ap.add_argument("--prompts-per-step", type=int, default=2)
    ap.add_argument("--max-completion", type=int, default=512)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--limit", type=int, default=0, help="use only the first N training rows (smoke test)")
    ap.add_argument("--cpu", action="store_true", help="smoke test on CPU")
    ap.add_argument("--tiny", action="store_true", help="smoke test with a tiny random model (no download)")
    a = ap.parse_args()

    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import GRPOConfig, GRPOTrainer

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    rows = load_rows(a.data)
    random.Random(a.seed).shuffle(rows)          # same order in both runs
    if a.limit:
        rows = rows[: a.limit]
    ds = Dataset.from_list([{
        "prompt": [{"role": "user", "content": r["prompt"]}],
        "row_json": json.dumps(r, ensure_ascii=False),
    } for r in rows])

    tok = AutoTokenizer.from_pretrained(a.model)
    if a.tiny:
        from transformers import AutoConfig
        cfg = AutoConfig.from_pretrained(a.model)
        cfg.hidden_size, cfg.intermediate_size = 64, 128
        cfg.num_hidden_layers, cfg.num_attention_heads, cfg.num_key_value_heads = 2, 4, 2
        cfg.layer_types = cfg.layer_types[:2] if getattr(cfg, "layer_types", None) else None
        model = AutoModelForCausalLM.from_config(cfg)
    else:
        model = AutoModelForCausalLM.from_pretrained(
            a.model, dtype=torch.float32 if a.cpu else torch.float16)

    cfg = GRPOConfig(
        output_dir=str(out),
        max_steps=a.steps,
        learning_rate=a.lr,
        per_device_train_batch_size=a.generations,          # completions per forward batch
        gradient_accumulation_steps=a.prompts_per_step,     # -> prompts-per-step prompts per update
        num_generations=a.generations,
        max_completion_length=a.max_completion,
        temperature=a.temperature,
        beta=0.0,                                           # no KL penalty: no reference model needed
        fp16=not a.cpu,
        use_cpu=a.cpu,
        gradient_checkpointing=not a.cpu,
        logging_steps=1,
        save_steps=40,
        save_total_limit=2,
        report_to="none",
        seed=a.seed,
    )
    peft_cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.0, task_type="CAUSAL_LM",
                          target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                                          "gate_proj", "up_proj", "down_proj"])
    reward = make_reward(a.mode, out / "completions.jsonl")
    trainer = GRPOTrainer(model=model, reward_funcs=reward, args=cfg, train_dataset=ds,
                          processing_class=tok, peft_config=peft_cfg)
    trainer.train()
    trainer.save_model(str(out / "adapter"))
    (out / "log_history.json").write_text(json.dumps(trainer.state.log_history, indent=1), encoding="utf-8")
    print("saved adapter to", out / "adapter")


if __name__ == "__main__":
    main()
