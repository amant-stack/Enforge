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

## Limits
Small models, small tasks, 2 attempts each, so a few points of difference is noise. The sandbox is not a security boundary. Ambiguities may remain in other specs. `gemini-3.5-flash` (the larger model) was too slow on the free tier (1 to 4 minutes per call), so it was left out; only about 10 of its attempts were run, and they are not included.

## Next steps
Spec-aware mutators (for example boundary values by type), more models, more attempts per task, a larger task set across other domains, and a trained-model run (GRPO) using the hardened checkers as the reward.
