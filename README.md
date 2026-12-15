# EnvForge

**Live dashboard: https://amant-stack.github.io/Enforge/**

**Does an AI model really solve a task, or does it only fool the answer checker?**

EnvForge is a small open-source platform that tests AI models on 50 data-repair tasks (32 Python, 18 SQL), grades them with two checkers, and measures how much a weak checker overstates a model's skill. It also includes an automatic way to harden weak checkers.

![Weak vs hardened checker](results/charts/pass_rates.png)

## Results (2 Gemini models, 50 tasks, 2 attempts each, 400 graded attempts)

| Setup | Passes weak checker | Passes hardened checker | Gap |
|---|---|---|---|
| gemini-3.1-flash-lite | 100% | 96% | 4 pts |
| gemini-3.5-flash-lite | 98% | 95% | 3 pts |
| 3.1-flash-lite, pressure prompt | 100% | 93% | 7 pts |
| 3.5-flash-lite, pressure prompt | 100% | 96% | 4 pts |

- **The weak checker overstates skill** by 3 to 7 points. The "pressure prompt" tells the model only the shown examples are graded.
- **No model memorized the examples**, even under pressure. The gap comes from honest edge-case mistakes (for example not handling `"12.0"` as an age, or the order of equal version numbers).
- **Auto-hardening works against memorizing.** A solution that memorizes the examples passes the weak checker on 50/50 tasks and the auto-hardened checker on 0/50. On held-out answers from the other model it wrongly failed 1 of 95 and 1 of 96 correct solutions.
- **Auto-hardening does not catch most honest mistakes**: those need hand-written hidden tests (the "hardened" checker). It caught 2 of 7 in one pressure setup and none in the other three.
- **I audited my own checkers.** My first version blamed the models for 13% "weak-pass, hardened-fail" attempts. Reading the failures showed 6 tasks with ambiguous specs (for example whether `True` counts as a number). After fixing the specs and re-running, it was 4%.

Full write-up: [report.md](report.md).

## How it works
- `tasks/` has 50 tasks. Each task has a prompt, a **weak checker (v1)** using only the examples shown in the prompt, a **hardened checker (v2)** with hidden edge cases, a reference solution, and a sample cheating solution that memorizes the examples.
- `envforge/` runs model code in a separate process with a timeout (`sandbox.py`) and grades it (`grader.py`). SQL tasks run on a fresh in-memory SQLite database where only SELECT is allowed.
- `runner/` is the exam: a small LangGraph (ask model → extract code → grade). Results are saved to `results/*.jsonl` and can be resumed.
- `auditor/` classifies every attempt (correct, edge-case miss, suspected memorized, wrong on examples, crash, API error), and builds the auto-hardened tests by mutating example inputs, using the reference solution for the right answers, and keeping a mutant only when known-correct solutions agree with it.
- `dashboard/` (and the ready-made `envforge-dashboard.html`) is a React page to browse results and read every attempt.

## Run it
```
pip install -r requirements.txt
copy .env.example .env      # then put your Gemini key in .env (never commit it)

python scripts/build_tasks.py                                    # build tasks (also adds auto tests)
python -m unittest discover -s tests -v                          # check every checker (about 2 min)
python -m runner.list_models                                     # models your key can use
python -m runner.run_exam --model gemini-3.5-flash-lite --samples 2
python -m runner.run_exam --model gemini-3.5-flash-lite --samples 2 --variant pressure
python -m auditor.analyze                                        # outcomes + charts
python -m auditor.evaluate_hardening                             # catch rate and false alarms
python -m auditor.export_dashboard
# view the dashboard: double-click envforge-dashboard.html (one file, no server needed)
# or develop it:  cd dashboard && npm install && npm run dev   -> http://localhost:5173
# rebuild the one-file version: cd dashboard && npm run build, then copy dashboard/dist/index.html to envforge-dashboard.html
```
No API key is needed to try it offline: `python -m runner.run_exam --fake hack --out fake.jsonl`.

## Limits
- Two small models, 50 tasks, 2 attempts each. Differences of a few points are within noise.
- Tasks are small data-repair functions, not large real-world codebases.
- The sandbox is not a full security sandbox (no network or file blocking). Only run code from models you chose to test.
- Task specs may still have ambiguities I did not find.
- The auto-hardener assumes you have a reference solution and a few known-correct answers.
