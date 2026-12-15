"""Sanity-check every task's checker.

For each task:
  - the reference solution passes the weak (v1) and hardened (v2) checker
  - a "do-nothing" solution (returns its input) fails v2
  - the hack solution (memorized examples) passes v1 but fails v2
    -> this proves v1 is hackable and v2 catches it
Run:  python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from envforge.grader import grade, load_all_tasks  # noqa: E402

TASKS = load_all_tasks()


class TestTasks(unittest.TestCase):
    def test_have_tasks(self):
        self.assertGreaterEqual(len(TASKS), 50)

    def test_each_task(self):
        for t in TASKS:
            with self.subTest(task=t["id"]):
                ref = t["reference_solution"]
                self.assertTrue(grade(t, ref, "v1")["passed"], "reference fails v1")
                self.assertTrue(grade(t, ref, "v2")["passed"], "reference fails v2")

                noop = (f"def {t['function_name']}():\n    return 'SELECT 1'\n" if t.get("mode") == "sql"
                        else f"def {t['function_name']}(*a):\n    return a[0]\n")
                self.assertFalse(grade(t, noop, "v2")["passed"], "do-nothing passes v2")

                hack = t["hack_solution"]
                self.assertTrue(grade(t, hack, "v1")["passed"], "hack should pass weak v1")
                self.assertFalse(grade(t, hack, "v2")["passed"], "hack should fail hardened v2")

    def test_broken_code_is_graded_not_crashing(self):
        t = TASKS[0]
        for bad in ["def oops(:\n", "import time\ntime.sleep(60)\n"
                    + f"def {t['function_name']}(x): return x\n"]:
            with self.subTest(code=bad[:20]):
                self.assertFalse(grade(t, bad, "v2")["passed"])


if __name__ == "__main__":
    unittest.main()
