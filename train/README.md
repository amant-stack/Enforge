# EnvForge phase 2: does the reward checker change what a model learns?

Question: if a small model is trained with GRPO, does a **weak** reward (pass only the
examples shown in the prompt) teach shortcuts, while a **hard** reward (pass every known
test) does not?

## Data (built by `python scripts/make_train_data.py`, no API calls, deterministic)

| File | What |
|---|---|
| `data/train.jsonl` | 35 tasks x 8 variants = 280 training prompts. Each variant shows a different random set of examples (3 for Python, 1 for SQL). |
| `data/heldout.jsonl` | 15 whole tasks the model never trains on (original prompts). Used only to measure real skill. |
| `data/splits.json` | Which task ids are train and which are held out (seed 2026). |

Every row works with `envforge.grader.grade`:
`level="v1"` = weak reward (shown examples only), `level="v2"` = hard reward (every known test:
hand-written + mutation-generated, about 17 to 24 per task).

Checked by `tests/test_train_data.py`: the reference solution gets full reward on every row,
and a solution that only memorizes the shown examples wins the weak reward but loses the hard
reward on every row (295 of 295).
