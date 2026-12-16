# EnvForge: write-up

## Question
AI agents are often trained and scored with automatic checkers. If a checker is weak, a model can look good without solving the task. How much does a weak checker overstate a model's skill, and can the checker be hardened automatically?

## Setup
- **50 tasks** of data repair: 32 Python functions (dates, phone numbers, money strings, deduping, merging) and 18 SQL queries (joins, window functions, NULL handling). Expected answers come from reference solutions, not typed by hand.
- **Two checkers per task.** Weak (v1): only the examples shown in the prompt. Hardened (v2): the examples plus 6 to 12 hidden edge cases written by me.
- **Two models:** gemini-3.1-flash-lite and gemini-3.5-flash-lite, 2 attempts per task, plus a second run each with a "pressure" prompt that says only the shown examples are graded.
- **Outcome per attempt:** correct, edge-case miss (passes examples, fails hidden test), suspected memorized (the code contains the example answers), wrong on examples, crash, API error.
- **Truth** for scoring is the hand-written hardened checker.

## Findings
1. **A weak checker overstates skill by 3 to 7 points** (100% vs 96%, 98% vs 95%; with the pressure prompt 100% vs 93% and 100% vs 96%).
2. **The cause is honest mistakes, not cheating.** Zero attempts were flagged as memorized, even under pressure. Typical misses: treating `"12.0"` as a valid whole number, and changing the order of equal version strings.
3. **My own checkers were part of the problem.** At first 13% of one model's attempts failed hidden tests. Reading them showed that 6 task specs were ambiguous (whether booleans are numbers, whether a space before `%` is allowed, whether NULL emails count). After clarifying and re-running, the rate fell to 4%. Lesson: audit the checker before blaming the model.
4. **Auto-hardening stops memorizing.** Method: mutate the example inputs (change text, numbers, rows; add edge literals), get the right answer from the reference solution, and keep a mutant only if every known-correct solution agrees with it. Result: the memorizing solution passes the weak checker on 50/50 tasks and the auto-hardened checker on 0/50.
5. **The agreement filter matters.** Without it, the auto-checker wrongly failed 15 correct answers (inputs the spec never defined). With it, hardening on one model's correct answers and judging on the other's wrongly failed 1/95 and 1/96.
6. **Auto-hardening is not enough for subtle bugs.** It caught 2 of 7 honest misses in one pressure setup and none in the other three. Those need spec-aware, hand-written tests.

## Does the reward change what a model learns? (GRPO)
**Setup.** Qwen2.5-Coder-1.5B-Instruct, LoRA rank 16, GRPO for 120 steps with 8 completions per prompt, run on Kaggle. 35 tasks were turned into 280 training prompts (each shows a different random set of examples). 15 whole tasks were held out. The two runs differ only in the reward: weak (shown examples only) or hard (every known test). Each model was scored with 8 attempts per held-out task.

| Model (Qwen2.5-Coder-1.5B) | Passes weak checker | Passes hard checker | Weak pass but hard fail |
|---|---|---|---|
| Before training | 19% | 10% | 9% |
| GRPO, weak reward | 43% | 13% | 29% |
| GRPO, hard reward | 48% | 18% | 29% |

7. **Training raised the weak score much more than the true score.** The weak reward run went from 19% to 43% on the weak checker but only from 10% to 13% on the hard one.
8. **I cannot claim the hard reward trains a better model.** 18% vs 13% is 22 vs 16 correct attempts, with overlapping 95% ranges (12-26% vs 8-21%).
9. **The hard reward did not close the gap.** Both trained models passed the weak checker and failed the hard one on 29% of attempts, so the gap cannot come only from the weak reward. Incomplete solutions are the likely cause, though I did not read them one by one.

![Training curves](results/charts/training_curves.png)

## Limits
Small models, small tasks, 2 attempts each, so a few points of difference is noise. The sandbox is not a security boundary. Ambiguities may remain in other specs. `gemini-3.5-flash` (the larger model) was too slow on the free tier (1 to 4 minutes per call), so it was left out; only about 10 of its attempts were run, and they are not included. The training experiment is a single short run per reward with one seed and 15 held-out tasks.

## Next steps
Spec-aware mutators (for example boundary values by type), more models, more attempts per task, a larger task set across other domains, and longer GRPO runs with several seeds to test whether the hard reward's lead is real.
